import hmac
import json
import os
import secrets
from contextlib import closing
from copy import deepcopy
from urllib.parse import urlsplit

from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, abort, g
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from career import STREAMS, ROLES, COURSES, academic_error, recommended_topic
from application_tracker import next_application_action, register_application_tracker
from mock_tests import register_mock_tests
from placement_report import register_placement_report
import coach
from resume_upload import MAX_BYTES, extract_resume
from resume_review import review_resume
from werkzeug.exceptions import RequestEntityTooLarge
from database import get_db, init_db
from ai_engine import (
    ROLE_KEYWORDS,
    generate_recommendations,
    evaluate_interview_response,
    analyze_resume_ats,
    evaluate_company_readiness,
    get_topics_for_stream,
    STREAM_TOPICS
)

app = Flask(__name__)
app.secret_key = os.environ.get('PREPGENIUS_SECRET_KEY') or secrets.token_hex(32)

app.jinja_env.globals.update(career_streams=STREAMS, career_roles=ROLES, academic_error=academic_error)

init_db()

FEATURES = {
    'courses': 'Courses', 'quiz': 'Assessments', 'coding': 'Practical Lab',
    'interview': 'Mock Interview', 'resume': 'Resume ATS', 'companies': 'Companies',
    'progress': 'Progress', 'coach_page': 'Placement Coach',
    'mock_tests': 'Timed mock tests', 'application_tracker': 'Application tracker',
    'placement_report': 'Placement report',
}
with closing(get_db()) as db, db:
    db.execute("CREATE TABLE IF NOT EXISTS DisabledFeatures (feature TEXT PRIMARY KEY)")
    db.execute("CREATE TABLE IF NOT EXISTS SuspendedStudents (user_id INTEGER PRIMARY KEY)")
    db.execute("CREATE TABLE IF NOT EXISTS ArchivedQuestions (question_id INTEGER PRIMARY KEY)")
    db.execute("CREATE TABLE IF NOT EXISTS CourseEdits (topic TEXT, position INTEGER, title TEXT, provider TEXT, url TEXT, PRIMARY KEY(topic,position))")


def live_catalog():
    catalog = deepcopy(COURSES)
    with closing(get_db()) as db:
        for row in db.execute('SELECT * FROM CourseEdits'):
            course = catalog.get(row['topic'])
            if not course:
                continue
            entries = [course, *course['alternatives']]
            if 0 <= row['position'] < len(entries):
                entries[row['position']].update({key: row[key] for key in ('title','provider','url')})
    return catalog



@app.before_request
def enforce_access():
    if request.endpoint == 'static':
        return
    with closing(get_db()) as db:
        g.disabled_features = {row[0] for row in db.execute('SELECT feature FROM DisabledFeatures')}
        if 'user_id' not in session:
            return
        user = db.execute("SELECT name, role FROM Users WHERE user_id=? AND user_id NOT IN (SELECT user_id FROM SuspendedStudents)", (session['user_id'],)).fetchone()
    if not user:
        session.clear()
        if request.endpoint == 'coach_message':
            return jsonify(error='Account access is unavailable.'), 403
        flash('Account access is unavailable.', 'error')
        return redirect(url_for('login'))
    session['name'], session['role'] = user['name'], user['role']
    feature = {
        'coach_message': 'coach_page',
        'submit_quiz': 'quiz',
        'assessment_review': 'progress',
        'practice_missed': 'progress' if 'progress' in g.disabled_features else 'quiz',
    }.get(request.endpoint, request.endpoint)
    if user['role'] == 'admin' and request.endpoint not in ('admin_panel','login','logout','register',None):
        if request.endpoint == 'coach_message':
            return jsonify(error='The placement coach is for students.'), 403
        return redirect(url_for('admin_panel'))
    if feature in g.disabled_features:
        if request.endpoint == 'coach_message':
            return jsonify(error='The placement coach is currently paused.'), 403
        flash(FEATURES[feature] + ' is currently paused.', 'error')
        return redirect(url_for('dashboard'))


def current_career():
    conn = get_db()
    try:
        row = conn.execute('SELECT stream, target_role FROM StudentProfile WHERE user_id=?', (session['user_id'],)).fetchone()
        return dict(row) if row else {'stream': '', 'target_role': 'Placement candidate'}
    finally:
        conn.close()


@app.get('/courses')
def courses():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    career = current_career()
    focus = recommended_topic(career['stream'], career['target_role'])
    selected = request.args.get('topic')
    ordered = sorted(COURSES, key=lambda topic: (
        topic != selected, topic != focus, COURSES[topic].get('stream') != career['stream'],
        topic not in get_topics_for_stream(career['stream'])
    ))
    return render_template('courses.html', courses=live_catalog(), topics=ordered, career=career, focus=focus)


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to continue.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            flash('Access Denied: Administrator permission required.', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated


@app.get('/coach')
@login_required
def coach_page():
    return render_template('coach.html', starters=coach.STARTERS, openai_enabled=bool(coach.api_key()))


@app.post('/api/coach')
def coach_message():
    if 'user_id' not in session:
        return jsonify(error='Please sign in again to continue.'), 401
    if not request.is_json:
        return jsonify(error='Send the chat message as JSON.'), 415
    if request.content_length is None or request.content_length > 65536:
        return jsonify(error='The chat request is too large.'), 413
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or data.get('mode') not in ('local', 'openai'):
        return jsonify(error='Select a valid chat mode.'), 400
    messages = data.get('messages')
    if not isinstance(messages, list) or not 1 <= len(messages) <= 9 or len(messages) % 2 == 0:
        return jsonify(error='Send a valid conversation ending with your message.'), 400

    history = []
    for index, message in enumerate(messages):
        role = 'assistant' if index % 2 else 'user'
        if not isinstance(message, dict) or message.get('role') != role:
            return jsonify(error='The conversation has an invalid message.'), 400
        content = message.get('content')
        limit = 6000 if role == 'assistant' else 1800
        if not isinstance(content, str) or not content.strip() or len(content) > limit:
            return jsonify(error='A message is empty or too long.'), 400
        history.append({'role': role, 'content': content.strip()})

    response = jsonify(coach.reply(history, data['mode'], app.logger, current_career(), live_catalog()))
    response.headers['Cache-Control'] = 'no-store'
    return response

# 1. Authentication (Multi-Stream Registration & Login)
@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form['password']
        conn = get_db()
        user = conn.execute('SELECT * FROM Users WHERE email = ? AND user_id NOT IN (SELECT user_id FROM SuspendedStudents)', (email,)).fetchone()
        conn.close()

        if user and check_password_hash(user['password_hash'], password):
            session.clear()
            session['user_id'] = user['user_id']
            session['name'] = user['name']
            session['role'] = user['role']
            if user['role'] == 'admin':
                return redirect(url_for('admin_panel'))
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password.', 'error')
    return render_template('index.html')

@app.route('/register', methods=['POST'])
def register():
    name = request.form['name'].strip()
    email = request.form['email'].strip().lower()
    password = request.form['password']
    stream = request.form.get('stream', '')
    degree = request.form.get('degree', '')
    target_role = request.form.get('target_role', '').strip()
    error = academic_error(stream, degree, target_role)
    if error:
        flash(error, 'error')
        return redirect(url_for('login'))

    if not name or not email or not password:
        flash('All fields are required.', 'error')
        return redirect(url_for('login'))

    conn = get_db()
    existing = conn.execute('SELECT * FROM Users WHERE email = ?', (email,)).fetchone()
    if existing:
        conn.close()
        flash('Email already registered! Please log in instead.', 'error')
        return redirect(url_for('login'))

    default_skills = ''

    cursor = conn.cursor()
    cursor.execute(
        'INSERT INTO Users (name, email, password_hash, role) VALUES (?, ?, ?, ?)',
        (name, email, generate_password_hash(password), 'student')
    )
    user_id = cursor.lastrowid
    cursor.execute('''
        INSERT INTO StudentProfile (user_id, stream, degree, branch, target_role, skills)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (user_id, stream, degree, '', target_role, default_skills))
    conn.commit()
    conn.close()

    session['user_id'] = user_id
    session['name'] = name
    session['role'] = 'student'
    flash(f'Account created for {stream} ({degree})! Welcome to PrepGenius.', 'success')
    return redirect(url_for('dashboard'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# 2. Multi-Stream Dashboard & AI Priority Engine
@app.route('/dashboard')
@login_required
def dashboard():
    conn = get_db()
    profile = conn.execute('SELECT * FROM StudentProfile WHERE user_id = ?', (session['user_id'],)).fetchone()
    user_id = session['user_id']
    next_action = (next_application_action(conn, user_id)
                   if 'application_tracker' not in g.disabled_features else None)
    active_mock = None
    if 'mock_tests' not in g.disabled_features:
        active_mock = conn.execute('''
            SELECT attempt_id FROM MockTestAttempts
            WHERE user_id = ? AND completed_at IS NULL AND deadline > unixepoch()
        ''', (user_id,)).fetchone()
    conn.close()

    stream = profile['stream'] if profile else 'IT & Computer Science'
    target_role = profile['target_role'] if profile else 'Full Stack Developer'
    recommendations = generate_recommendations(session['user_id'], stream, target_role)
    return render_template('dashboard.html', profile=profile, recommendations=recommendations,
                           next_action=next_action, active_mock=active_mock)

# 3. Student Profile Management
@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    conn = get_db()
    if request.method == 'POST':
        values = request.form
        stream = values.get('stream', '')
        degree = values.get('degree', '')
        target_role = values.get('target_role', '').strip()
        error = academic_error(stream, degree, target_role)
        branch, skills, interests = (values.get(k, '').strip() for k in ('branch', 'skills', 'interests'))
        try:
            cgpa = float(values.get('cgpa', ''))
            graduation_year = int(values.get('graduation_year', ''))
            if not 0 <= cgpa <= 10 or not 1900 <= graduation_year <= 2100:
                raise ValueError
        except ValueError:
            error = error or 'Enter a CGPA from 0 to 10 and a graduation year from 1900 to 2100.'
        if not branch:
            error = error or 'Enter your branch or specialization.'
        if error:
            conn.close()
            flash(error, 'error')
            return render_template('profile.html', profile=values), 400

        conn.execute('''
            UPDATE StudentProfile
            SET stream=?, degree=?, branch=?, cgpa=?, graduation_year=?, target_role=?, skills=?, interests=?
            WHERE user_id=?
        ''', (stream, degree, branch, cgpa, graduation_year, target_role, skills, interests, session['user_id']))
        conn.commit()
        flash('Profile & Stream updated! Your AI recommendations have automatically adapted.', 'success')

    prof = conn.execute('SELECT * FROM StudentProfile WHERE user_id = ?', (session['user_id'],)).fetchone()
    conn.close()
    return render_template('profile.html', profile=prof)

# 4. Stream-Adaptive Aptitude & Domain Assessments
@app.route('/quiz', methods=['GET', 'POST'])
@login_required
def quiz():
    conn = get_db()
    prof = conn.execute('SELECT stream FROM StudentProfile WHERE user_id = ?', (session['user_id'],)).fetchone()
    stream = prof['stream'] if prof else 'IT & Computer Science'
    topics = get_topics_for_stream(stream)

    selected_topic = request.form.get('topic') or request.args.get('topic') or topics[0]
    if selected_topic not in topics:
        selected_topic = topics[0]

    questions = conn.execute('SELECT * FROM Questions WHERE topic=? AND stream IN (?, ?) AND question_id NOT IN (SELECT question_id FROM ArchivedQuestions)', (selected_topic, stream, 'All')).fetchall()
    conn.close()
    return render_template('quiz.html', topics=topics, selected_topic=selected_topic, questions=questions, stream=stream)

@app.route('/submit_quiz', methods=['POST'])
@login_required
def submit_quiz():
    topic = request.form['topic']
    conn = get_db()
    prof = conn.execute('SELECT stream FROM StudentProfile WHERE user_id=?', (session['user_id'],)).fetchone()
    questions = conn.execute('SELECT * FROM Questions WHERE topic=? AND stream IN (?, ?) AND question_id NOT IN (SELECT question_id FROM ArchivedQuestions)', (topic, prof['stream'], 'All')).fetchall() if prof else []
    if not questions:
        conn.close()
        flash('No active questions are available for this topic.', 'error')
        return redirect(url_for('quiz'))

    score = 0
    max_score = len(questions)
    category = questions[0]['category'] if questions else 'General'

    cursor = conn.cursor()
    cursor.execute(
        'INSERT INTO AssessmentAttempts (user_id, category, topic, total_score, max_score) VALUES (?, ?, ?, ?, ?)',
        (session['user_id'], category, topic, 0, max_score)
    )
    attempt_id = cursor.lastrowid

    for q in questions:
        user_ans = request.form.get(f"q_{q['question_id']}", '')
        is_correct = 1 if user_ans == q['answer_key'] else 0
        if is_correct:
            score += 1
        cursor.execute(
            'INSERT INTO Responses (attempt_id, question_id, answer, is_correct) VALUES (?, ?, ?, ?)',
            (attempt_id, q['question_id'], user_ans, is_correct)
        )
        cursor.execute(
            'INSERT INTO ResponseSnapshots (response_id, question_text, answer_key) VALUES (?, ?, ?)',
            (cursor.lastrowid, q['question_text'], q['answer_key'])
        )

    cursor.execute('UPDATE AssessmentAttempts SET total_score = ? WHERE attempt_id = ?', (score, attempt_id))
    conn.commit()
    conn.close()

    flash(f'Assessment submitted! You scored {score}/{max_score} in {topic}.', 'success')
    if 'progress' in g.disabled_features:
        return redirect(url_for('quiz', topic=topic))
    return redirect(url_for('assessment_review', attempt_id=attempt_id))

# 5. Practical Sandbox: Coding (IT) & Case Study Simulator (MBA)
@app.route('/coding', methods=['GET', 'POST'])
@login_required
def coding():
    conn = get_db()
    prof = conn.execute('SELECT stream FROM StudentProfile WHERE user_id = ?', (session['user_id'],)).fetchone()
    stream = prof['stream'] if prof else 'IT & Computer Science'
    is_mba = (stream == 'Management & Commerce (MBA)')

    result = None
    if is_mba:
        problem_title = "MBA Strategy Case: Reducing E-Commerce Customer Churn"
        submission_text = request.form.get('code', 'We should analyze customer retention data, conduct a SWOT analysis, improve onboarding experience, and measure ROI across marketing channels.')
    else:
        problem_title = "IT Coding Challenge: Check Palindrome String"
        submission_text = request.form.get('code', 'def is_palindrome(s):\n    # Write your Python logic here\n    return s == s[::-1]')

    if request.method == 'POST':
        if is_mba:
            text_low = submission_text.lower()
            checks = [
                ('Customer Retention / Churn Analysis', any(w in text_low for w in ['retention', 'churn', 'customer', 'loyalty'])),
                ('Strategic Framework (SWOT / Market / Pricing)', any(w in text_low for w in ['swot', 'strategy', 'market', 'pricing', 'competitor'])),
                ('Measurable Financial Impact (ROI / Cost / Revenue)', any(w in text_low for w in ['roi', 'revenue', 'cost', 'profit', 'kpi']))
            ]
        else:
            checks = [
                ('Function signature defined (def is_palindrome)', 'def is_palindrome' in submission_text),
                ('Return statement present', 'return' in submission_text),
                ('Handles string reversal/indexing logic', any(k in submission_text for k in ['[::-1]', 'reversed', 'while', 'for']))
            ]

        passed = sum(1 for _, ok in checks if ok)
        result = {'passed': passed, 'total': len(checks), 'checks': checks}

        conn.execute(
            'INSERT INTO PracticalSubmissions (user_id, problem_title, submission_text, passed_tests, total_tests) VALUES (?, ?, ?, ?, ?)',
            (session['user_id'], problem_title, submission_text, passed, len(checks))
        )
        conn.commit()

    conn.close()
    return render_template('coding.html', code_input=submission_text, result=result, is_mba=is_mba, problem_title=problem_title)

# 6. Stream-Adaptive Mock Interview Evaluator
@app.route('/interview', methods=['GET', 'POST'])
@login_required
def interview():
    conn = get_db()
    prof = conn.execute('SELECT stream FROM StudentProfile WHERE user_id = ?', (session['user_id'],)).fetchone()
    stream = prof['stream'] if prof else 'IT & Computer Science'
    conn.close()

    if stream == 'Management & Commerce (MBA)':
        questions = {
            'intro': 'Tell me about yourself, your MBA specialization, internships, and leadership goals.',
            'mba_case': 'A retail brand is losing market share to online competitors. How would you build a turnaround strategy?'
        }
    else:
        questions = {
            'intro': 'Tell me about yourself, your technical degree, projects, and software career goals.',
            'oop': 'Explain the four core pillars of Object-Oriented Programming (OOP) with a practical example.',
            'dbms': 'What are ACID properties in DBMS, and why is normalization important?'
        }

    if stream not in STREAM_TOPICS:
        questions = {'intro': f'Introduce yourself and describe a project from {stream} that prepares you for your target role.'}
    selected_key = request.form.get('q_key', 'intro')
    if selected_key not in questions:
        selected_key = 'intro'
    feedback_data = None

    if request.method == 'POST' and 'answer_text' in request.form:
        answer_text = request.form['answer_text'].strip()
        score, feedback = evaluate_interview_response(selected_key, answer_text)
        feedback_data = {'score': score, 'feedback': feedback, 'answer': answer_text}

        conn = get_db()
        conn.execute(
            'INSERT INTO InterviewSubmissions (user_id, question_text, response_text, score, feedback) VALUES (?, ?, ?, ?, ?)',
            (session['user_id'], questions[selected_key], answer_text, score, feedback)
        )
        conn.commit()
        conn.close()

    return render_template('interview.html', questions=questions, selected_key=selected_key, feedback_data=feedback_data)

# 7. NEW MODULE: Resume & ATS Keyword Analyzer
@app.route('/resume', methods=['GET', 'POST'])
@login_required
def resume():
    resume_text = ''
    job_text = ''
    upload_error = None
    if request.method == 'POST':
        request.max_content_length = MAX_BYTES + 512 * 1024
        try:
            resume_text = request.form.get('resume_text', '')
            job_text = request.form.get('job_text', '').strip()
            upload = request.files.get('resume_file')
            if upload and upload.filename:
                resume_text = extract_resume(upload)
            elif not resume_text.strip():
                upload_error = 'Choose a resume file or paste its text first.'
            if len(job_text) > 12000:
                upload_error = 'Shorten the job description to 12,000 characters and scan again.'
        except RequestEntityTooLarge:
            upload_error = 'This upload is too large. Choose a resume up to 5 MB.'
        except ValueError as error:
            upload_error = str(error)

    conn = get_db()
    prof = conn.execute('SELECT * FROM StudentProfile WHERE user_id = ?', (session['user_id'],)).fetchone()
    target_role = prof['target_role'] if prof else 'Full Stack Developer'

    scan_result = None
    if request.method == 'POST' and not upload_error and resume_text.strip():
        score, matched, missing = analyze_resume_ats(resume_text, target_role)
        scan_result = {'score': score, 'matched': matched, 'missing': missing}
        scan_result['review'] = review_resume(resume_text, target_role, missing, job_text, ROLE_KEYWORDS)
        conn.execute(
            'INSERT INTO ResumeScans (user_id, ats_score, matched_keywords, missing_keywords) VALUES (?, ?, ?, ?)',
            (session['user_id'], score, ', '.join(matched), ', '.join(missing))
        )
        conn.commit()

    conn.close()
    return render_template('resume.html', target_role=target_role, resume_text=resume_text, job_text=job_text, scan_result=scan_result, upload_error=upload_error, has_role_benchmark=target_role in ROLE_KEYWORDS)

# 8. NEW MODULE: Company Eligibility & Placement Readiness
@app.route('/companies')
@login_required
def companies():
    conn = get_db()
    prof = conn.execute('SELECT * FROM StudentProfile WHERE user_id = ?', (session['user_id'],)).fetchone()
    stream = prof['stream'] if prof else 'IT & Computer Science'
    cgpa = prof['cgpa'] if prof else 8.0

    rows = conn.execute('SELECT total_score, max_score FROM AssessmentAttempts WHERE user_id = ?', (session['user_id'],)).fetchall()
    conn.close()

    total_c = sum(r['total_score'] for r in rows)
    total_m = sum(r['max_score'] for r in rows)
    avg_acc = round((total_c / total_m) * 100, 1) if total_m > 0 else 0.0

    company_list = evaluate_company_readiness(stream, cgpa, avg_acc)
    return render_template('companies.html', profile=prof, avg_acc=avg_acc, company_list=company_list)

# 9. Progress Report & Visual Analytics
@app.route('/progress')
@login_required
def progress():
    conn = get_db()
    prof = conn.execute('SELECT stream FROM StudentProfile WHERE user_id = ?', (session['user_id'],)).fetchone()
    stream = prof['stream'] if prof else 'IT & Computer Science'
    topics = get_topics_for_stream(stream)

    topic_stats = []
    for topic in topics:
        rows = conn.execute(
            'SELECT total_score, max_score FROM AssessmentAttempts WHERE user_id = ? AND topic = ?',
            (session['user_id'], topic)
        ).fetchall()
        attempts_count = len(rows)
        correct = sum(r['total_score'] for r in rows)
        total = sum(r['max_score'] for r in rows)
        accuracy = round((correct / total) * 100, 1) if total > 0 else 0
        topic_stats.append({'topic': topic, 'attempts': attempts_count, 'correct': correct, 'total': total, 'accuracy': accuracy})

    history = conn.execute(
        'SELECT * FROM AssessmentAttempts WHERE user_id = ? ORDER BY completed_at DESC',
        (session['user_id'],)
    ).fetchall()
    conn.close()
    return render_template('progress.html', topic_stats=topic_stats, history=history)

def student_attempt(db, attempt_id):
    attempt = db.execute(
        'SELECT * FROM AssessmentAttempts WHERE attempt_id = ? AND user_id = ?',
        (attempt_id, session['user_id'])
    ).fetchone()
    if attempt is None:
        abort(404)
    return attempt


def missed_questions(db, attempt):
    return db.execute('''
        SELECT q.question_id, q.question_text, q.opt_a, q.opt_b, q.opt_c, q.opt_d, q.answer_key
        FROM Responses AS r
        JOIN Questions AS q ON q.question_id = r.question_id
        JOIN StudentProfile AS p ON p.user_id = ?
        WHERE r.attempt_id = ? AND r.is_correct = 0 AND q.topic = ?
          AND q.stream IN (p.stream, 'All')
          AND q.question_id NOT IN (SELECT question_id FROM ArchivedQuestions)
        ORDER BY r.response_id
    ''', (attempt['user_id'], attempt['attempt_id'], attempt['topic'])).fetchall()


@app.get('/progress/assessments/<int:attempt_id>')
@login_required
def assessment_review(attempt_id):
    with closing(get_db()) as db:
        attempt = student_attempt(db, attempt_id)
        can_practice = 'quiz' not in g.disabled_features and bool(missed_questions(db, attempt))

        responses = db.execute('''
            SELECT r.answer, r.is_correct,
                   COALESCE(s.question_text, q.question_text) AS question_text,
                   COALESCE(s.answer_key, q.answer_key) AS answer_key,
                   s.response_id IS NOT NULL AS has_snapshot
            FROM Responses AS r
            LEFT JOIN ResponseSnapshots AS s ON s.response_id = r.response_id
            LEFT JOIN Questions AS q ON q.question_id = r.question_id
            WHERE r.attempt_id = ?
            ORDER BY r.response_id
        ''', (attempt_id,)).fetchall()

    return render_template('assessment_review.html', attempt=attempt, responses=responses,
                           can_practice=can_practice)


@app.route('/progress/assessments/<int:attempt_id>/practice', methods=['GET', 'POST'])
@login_required
def practice_missed(attempt_id):
    with closing(get_db()) as db:
        attempt = student_attempt(db, attempt_id)
        questions = missed_questions(db, attempt)
    if not questions:
        flash('There are no missed questions available to practice for this attempt.', 'success')
        return redirect(url_for('assessment_review', attempt_id=attempt_id))

    # Detect bank edits between display and submission before grading the round.
    content = json.dumps([tuple(q) for q in questions]).encode()
    version = hmac.digest(app.secret_key.encode(), content, 'sha256').hex()
    answers = {}
    score = None
    if request.method == 'POST':
        if request.form.get('version') != version:
            flash('The questions changed. Try the updated practice round below.', 'error')
            return redirect(url_for('practice_missed', attempt_id=attempt_id))
        for q in questions:
            choice = request.form.get(f"q_{q['question_id']}")
            if choice not in (q['opt_a'], q['opt_b'], q['opt_c'], q['opt_d']):
                flash('Choose an answer for every question.', 'error')
                break
            answers[q['question_id']] = choice
        else:
            score = sum(answers[q['question_id']] == q['answer_key'] for q in questions)

    return render_template('practice_missed.html', attempt=attempt, questions=questions,
                           version=version, answers=answers, score=score)


# 10. Admin Panel (Multi-Stream Question Bank Manager)
@app.route('/admin', methods=['GET', 'POST'])
@admin_required
def admin_panel():
    sections = ('overview', 'accounts', 'questions', 'features', 'security', 'library')
    section = request.values.get('section', 'overview')
    if section not in sections:
        abort(404)
    token = session.setdefault('admin_token', secrets.token_urlsafe(32))
    topics = list(dict.fromkeys(t for group in STREAM_TOPICS.values() for t in group))
    with closing(get_db()) as db, db:
        if request.method == 'POST':
            if not secrets.compare_digest(request.form.get('token', ''), token):
                abort(403)
            f = request.form
            action = f.get('action')
            if action == 'feature':
                key = f.get('feature')
                if key not in FEATURES:
                    abort(400)
                toggle_record(db, 'DisabledFeatures', 'feature', key, f.get('disabled'))
            elif action == 'account':
                uid = f.get('uid', type=int)
                user = db.execute("SELECT role FROM Users WHERE user_id=?", (uid,)).fetchone()
                if not user or user['role'] != 'student':
                    abort(400)
                toggle_record(db, 'SuspendedStudents', 'user_id', uid, f.get('disabled'))
            elif action == 'role':
                uid = f.get('uid',type=int)
                target = db.execute('SELECT u.role, p.profile_id FROM Users u LEFT JOIN StudentProfile p USING(user_id) WHERE u.user_id=? AND u.user_id NOT IN (SELECT user_id FROM SuspendedStudents)',(uid,)).fetchone()
                credential = db.execute('SELECT password_hash FROM Users WHERE user_id=?',(session['user_id'],)).fetchone()[0]
                role = f.get('role')
                if (uid == session['user_id'] or not target or not target['profile_id'] or role not in ('admin','student')
                    or not check_password_hash(credential,f.get('current',''))):
                    flash('Role change declined. Check the account and your administrator password.', 'error')
                    return redirect(url_for('admin_panel', section='accounts'))
                db.execute('UPDATE Users SET role=? WHERE user_id=?',(role,uid))
            elif action == 'course':
                topic = f.get('topic')
                pos = f.get('position', type=int)
                title, provider, url = (f.get(k,'').strip() for k in ('title','provider','url'))
                if topic not in COURSES or pos is None or not 0 <= pos <= len(COURSES[topic]['alternatives']):
                    abort(400)
                if not title or not provider or not url.startswith('https://') or not urlsplit(url).hostname:
                    flash('Enter a title, provider and valid HTTPS course link.', 'error')
                    return redirect(url_for('admin_panel', section='library'))
                db.execute('INSERT OR REPLACE INTO CourseEdits VALUES(?,?,?,?,?)', (topic,pos,title,provider,url))
            elif action == 'password':
                old = db.execute('SELECT password_hash FROM Users WHERE user_id=?', (session['user_id'],)).fetchone()[0]
                password = f.get('password','')
                if not check_password_hash(old, f.get('current','')) or len(password)<10 or password != f.get('confirm'):
                    flash('Check the current password and enter the same new password twice (10 or more characters).', 'error')
                    return redirect(url_for('admin_panel', section='security'))
                db.execute('UPDATE Users SET password_hash=? WHERE user_id=?', (generate_password_hash(password),session['user_id']))
            elif action in ('save_question','archive'):
                qid = f.get('qid', type=int)
                if f.get('qid') and not db.execute('SELECT 1 FROM Questions WHERE question_id=?',(qid,)).fetchone():
                    abort(404)
                if action == 'archive':
                    if not qid:
                        abort(400)
                    toggle_record(db, 'ArchivedQuestions', 'question_id', qid, f.get('disabled'))
                else:
                    fields = ('stream','category','topic','difficulty','question_text','opt_a','opt_b','opt_c','opt_d')
                    values = [f.get(k,'').strip() for k in fields]
                    choice = f.get('correct')
                    allowed_topics = topics if values[0] == 'All' else get_topics_for_stream(values[0])
                    if (not all(values) or values[0] not in ('All', *STREAMS) or values[1] not in ('Aptitude','Technical','Domain')
                        or values[2] not in allowed_topics or values[3] not in ('Easy','Medium','Hard')
                        or choice not in fields[5:] or len(set(values[5:])) != 4):
                        flash('Check the stream, topic and four distinct answer choices.', 'error')
                        return redirect(url_for('admin_panel', section='questions', edit=qid))
                    values.append(values[fields.index(choice)])
                    if qid:
                        db.execute('UPDATE Questions SET stream=?,category=?,topic=?,difficulty=?,question_text=?,opt_a=?,opt_b=?,opt_c=?,opt_d=?,answer_key=? WHERE question_id=?', (*values,qid))
                    else:
                        db.execute('INSERT INTO Questions(stream,category,topic,difficulty,question_text,opt_a,opt_b,opt_c,opt_d,answer_key) VALUES(?,?,?,?,?,?,?,?,?,?)', values)
            else:
                abort(400)
            flash('Changes saved.', 'success')
            return redirect(url_for('admin_panel', section=section))

        users = db.execute('SELECT u.user_id,u.name,u.email,u.role,u.created_at,p.profile_id,s.user_id IS NOT NULL AS suspended FROM Users u LEFT JOIN StudentProfile p USING(user_id) LEFT JOIN SuspendedStudents s USING(user_id) ORDER BY u.user_id').fetchall()
        questions = db.execute('SELECT q.*, a.question_id IS NOT NULL AS archived FROM Questions q LEFT JOIN ArchivedQuestions a USING(question_id) ORDER BY q.question_id DESC').fetchall()
        edit = request.args.get('edit', type=int)
        question = next((q for q in questions if q['question_id']==edit), {})
        if edit and not question:
            abort(404)
        attempts = db.execute('SELECT COUNT(*) FROM AssessmentAttempts').fetchone()[0]
    return render_template('admin.html', section=section, users=users, questions=questions, question=question,
                           catalog=live_catalog() if section == 'library' else {}, topics=topics, features=FEATURES, token=token, attempts=attempts)


def toggle_record(db, table, column, value, disabled):
    # Table and column are fixed by the calling admin action.
    if disabled == '1':
        db.execute(f'INSERT OR IGNORE INTO {table} ({column}) VALUES (?)', (value,))
    elif disabled == '0':
        db.execute(f'DELETE FROM {table} WHERE {column}=?', (value,))
    else:
        abort(400)


register_mock_tests(app, login_required)
register_application_tracker(app, login_required)
register_placement_report(app, login_required)

if __name__ == '__main__':
    app.run()
