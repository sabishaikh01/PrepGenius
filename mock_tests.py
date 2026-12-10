import json
import secrets
import time
from contextlib import closing

from flask import abort, flash, jsonify, redirect, render_template, request, session, url_for

from database import get_db


QUESTION_LIMIT = 10
SECONDS_PER_QUESTION = 60
ELIGIBLE_QUESTIONS = '''
    FROM Questions AS q
    WHERE q.stream IN ('All', ?)
      AND NOT EXISTS (SELECT 1 FROM ArchivedQuestions AS a WHERE a.question_id = q.question_id)
'''


def draw_questions(db, stream):
    # Sample each topic once before sampling a second question from any topic.
    rows = db.execute('''
        SELECT *, ROW_NUMBER() OVER (PARTITION BY topic ORDER BY RANDOM()) AS topic_rank
    ''' + ELIGIBLE_QUESTIONS + ' ORDER BY topic_rank, RANDOM() LIMIT ?',
        (stream, QUESTION_LIMIT)).fetchall()
    return [
        dict(topic=row['topic'], prompt=row['question_text'], key=row['answer_key'],
             options=[row['opt_a'], row['opt_b'], row['opt_c'], row['opt_d']])
        for row in rows
    ]


def grade(questions, answers):
    totals = {}
    for index, question in enumerate(questions):
        topic = totals.setdefault(question['topic'], {'correct': 0, 'total': 0})
        topic['total'] += 1
        topic['correct'] += answers.get(str(index)) == question['key']
    return totals


def finish(db, attempt, completed_at, questions, answers):
    score = sum(topic['correct'] for topic in grade(questions, answers).values())
    db.execute('''
        UPDATE MockTestAttempts SET answers_json = ?, completed_at = ?, total_score = ?
        WHERE attempt_id = ? AND completed_at IS NULL
    ''', (json.dumps(answers), completed_at, score, attempt['attempt_id']))


def finalize_expired_mock(db, user_id, now):
    """Grade an expired test or return the student's active attempt in the caller's transaction."""
    active = db.execute('''
        SELECT * FROM MockTestAttempts WHERE user_id = ? AND completed_at IS NULL
    ''', (user_id,)).fetchone()
    if active and active['deadline'] <= now:
        finish(db, active, active['deadline'], json.loads(active['questions_json']),
               json.loads(active['answers_json']))
        return None
    return active


def register_mock_tests(app, login_required):
    with closing(get_db()) as db, db:
        db.execute('''
            CREATE TABLE IF NOT EXISTS MockTestAttempts (
                attempt_id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES Users(user_id),
                started_at INTEGER NOT NULL,
                deadline INTEGER NOT NULL,
                completed_at INTEGER,
                questions_json TEXT NOT NULL,
                answers_json TEXT NOT NULL DEFAULT '{}',
                total_score INTEGER,
                max_score INTEGER NOT NULL
            )
        ''')
        db.execute('''
            CREATE UNIQUE INDEX IF NOT EXISTS one_active_mock_per_student
            ON MockTestAttempts(user_id) WHERE completed_at IS NULL
        ''')

    @app.route('/mock-tests', methods=['GET', 'POST'])
    @login_required
    def mock_tests():
        user_id = session['user_id']
        token = session.setdefault('mock_token', secrets.token_urlsafe(24))
        action = request.form.get('action') if request.method == 'POST' else None
        if request.method == 'POST':
            if request.form.get('token') != token:
                abort(403)
            if action not in ('start', 'save_choice', 'save', 'submit'):
                abort(400)

        with closing(get_db()) as db, db:
            # Serialize saves, final submissions and deadline checks.
            db.execute('BEGIN IMMEDIATE')
            now = int(time.time())
            active = finalize_expired_mock(db, user_id, now)

            profile = db.execute('SELECT stream FROM StudentProfile WHERE user_id = ?', (user_id,)).fetchone()
            stream = profile['stream'] if profile else 'IT & Computer Science'

            if action == 'start':
                if active:
                    return redirect(url_for('mock_tests', attempt=active['attempt_id']))
                questions = draw_questions(db, stream)
                if not questions:
                    flash('No mock questions are available for your stream yet.', 'error')
                    return redirect(url_for('mock_tests'))
                deadline = now + len(questions) * SECONDS_PER_QUESTION
                row = db.execute('''
                    INSERT INTO MockTestAttempts (user_id, started_at, deadline, questions_json, max_score)
                    VALUES (?, ?, ?, ?, ?)
                ''', (user_id, now, deadline, json.dumps(questions), len(questions)))
                return redirect(url_for('mock_tests', attempt=row.lastrowid))

            raw_id = request.form.get('attempt') if action else request.args.get('attempt')
            if raw_id is None and not action:
                history = db.execute('''
                    SELECT attempt_id, datetime(completed_at, 'unixepoch') AS date_utc, total_score, max_score
                    FROM MockTestAttempts WHERE user_id = ? AND completed_at IS NOT NULL
                    ORDER BY completed_at DESC, attempt_id DESC LIMIT 10
                ''', (user_id,)).fetchall()
                available = db.execute('SELECT COUNT(*) ' + ELIGIBLE_QUESTIONS, (stream,)).fetchone()[0]
                return render_template('mock_tests.html', active=active, history=history, token=token,
                                       count=min(available, QUESTION_LIMIT))

            attempt = db.execute('SELECT * FROM MockTestAttempts WHERE attempt_id = ? AND user_id = ?',
                                 (raw_id, user_id)).fetchone()
            if not attempt:
                abort(404)
            questions = json.loads(attempt['questions_json'])
            answers = json.loads(attempt['answers_json'])
            result_url = url_for('mock_tests', attempt=attempt['attempt_id'])
            if action and attempt['completed_at'] is not None:
                if action == 'save_choice':
                    return jsonify(finished=True, url=result_url)
                return redirect(result_url)

            if action == 'save_choice':
                index = request.form.get('index', type=int)
                choice = request.form.get('choice')
                if index is None or not 0 <= index < len(questions) or choice not in questions[index]['options']:
                    abort(400)
                answers[str(index)] = choice
            elif action in ('save', 'submit'):
                for index, question in enumerate(questions):
                    choice = request.form.get(f'q_{index}')
                    if choice is not None:
                        if choice not in question['options']:
                            abort(400)
                        answers[str(index)] = choice
            if action == 'submit':
                finish(db, attempt, now, questions, answers)
                return redirect(result_url)
            if action:
                db.execute('UPDATE MockTestAttempts SET answers_json = ? WHERE attempt_id = ?',
                           (json.dumps(answers), attempt['attempt_id']))
                if action == 'save_choice':
                    return jsonify(saved=True)
                flash('Your mock test answers were saved.', 'success')
                return redirect(result_url)

        finished = attempt['completed_at'] is not None
        return render_template('mock_tests.html', attempt=attempt, questions=questions, answers=answers,
                               token=token, remaining=max(0, attempt['deadline'] - now),
                               breakdown=grade(questions, answers) if finished else None)
