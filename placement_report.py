from contextlib import closing
from datetime import datetime, timezone

from flask import g, make_response, render_template, session

from database import get_db
from mock_tests import finalize_expired_mock


def register_placement_report(app, login_required):
    @app.get('/placement-report')
    @login_required
    def placement_report():
        user_id = session['user_id']
        disabled = g.disabled_features
        quiz_visible = 'progress' not in disabled and 'quiz' not in disabled
        topics = []
        mocks = []
        activities = []

        generated = datetime.now(timezone.utc)
        with closing(get_db()) as db, db:
            if 'mock_tests' not in disabled:
                db.execute('BEGIN IMMEDIATE')
                finalize_expired_mock(db, user_id, int(generated.timestamp()))
            else:
                db.execute('BEGIN')
            student = db.execute('''
                SELECT u.name, p.degree, p.branch, p.graduation_year, p.target_role
                FROM Users u LEFT JOIN StudentProfile p ON p.user_id = u.user_id
                WHERE u.user_id = ?
            ''', (user_id,)).fetchone()
            if quiz_visible:
                topics = db.execute('''
                    SELECT topic, COUNT(*) AS attempts, SUM(total_score) AS correct,
                           SUM(max_score) AS possible, DATE(MAX(completed_at)) AS latest
                    FROM AssessmentAttempts WHERE user_id = ?
                    GROUP BY topic ORDER BY latest DESC, topic
                ''', (user_id,)).fetchall()
            if 'mock_tests' not in disabled:
                mocks = db.execute('''
                    SELECT total_score, max_score, DATE(completed_at, 'unixepoch') AS completed
                    FROM MockTestAttempts WHERE user_id = ? AND completed_at IS NOT NULL
                    ORDER BY completed_at DESC, attempt_id DESC LIMIT 3
                ''', (user_id,)).fetchall()

            if 'coding' not in disabled:
                practical = db.execute('''
                    SELECT problem_title AS detail, passed_tests || '/' || total_tests || ' checks' AS result,
                           DATE(submitted_at) AS completed
                    FROM PracticalSubmissions WHERE user_id = ?
                    ORDER BY submitted_at DESC, sub_id DESC LIMIT 1
                ''', (user_id,)).fetchone()
                activities.append(('Practical lab', practical))
            if 'interview' not in disabled:
                interview = db.execute('''
                    SELECT question_text AS detail, score || '/100' AS result, DATE(submitted_at) AS completed
                    FROM InterviewSubmissions WHERE user_id = ?
                    ORDER BY submitted_at DESC, int_id DESC LIMIT 1
                ''', (user_id,)).fetchone()
                activities.append(('Interview rubric', interview))
            if 'resume' not in disabled:
                resume = db.execute('''
                    SELECT 'Resume keyword match' AS detail, ats_score || '%' AS result,
                           DATE(scanned_at) AS completed
                    FROM ResumeScans WHERE user_id = ?
                    ORDER BY scanned_at DESC, scan_id DESC LIMIT 1
                ''', (user_id,)).fetchone()
                activities.append(('Resume scan', resume))

        response = make_response(render_template(
            'placement_report.html', student=student, topics=topics, mocks=mocks,
            activities=activities, quiz_visible=quiz_visible, generated=generated.date()
        ))
        response.cache_control.no_store = True
        return response
