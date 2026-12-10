import secrets
from contextlib import closing
from datetime import date

from flask import abort, flash, redirect, render_template, request, session, url_for

from database import get_db


STAGES = ('Saved', 'Applied', 'Assessment', 'Interview', 'Offer', 'Closed')


def next_application_action(db, user_id):
    return db.execute('''
        SELECT company, COALESCE(NULLIF(next_action, ''), 'Follow up') AS next_action, due_date
        FROM PlacementApplications WHERE user_id=? AND stage!='Closed'
          AND (next_action!='' OR due_date!='')
        ORDER BY due_date='', due_date, application_id LIMIT 1
    ''', (user_id,)).fetchone()


def read_application(form):
    values = {key: form.get(key, '').strip() for key in
              ('company', 'role', 'stage', 'next_action', 'due_date')}
    for field in ('company', 'role'):
        if not 1 <= len(values[field]) <= 120:
            return values, f'Enter a {field} between 1 and 120 characters.'
    if values['stage'] not in STAGES:
        return values, 'Choose an application stage from the list.'
    if len(values['next_action']) > 200:
        return values, 'Keep your next action within 200 characters.'
    if values['due_date']:
        try:
            day = date.fromisoformat(values['due_date'])
            if day.isoformat() != values['due_date']:
                raise ValueError
        except ValueError:
            return values, 'Enter a valid follow-up date.'
    return values, ''


def register_application_tracker(app, login_required):
    with closing(get_db()) as db, db:
        db.execute('''
            CREATE TABLE IF NOT EXISTS PlacementApplications (
                application_id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES Users(user_id),
                company TEXT NOT NULL,
                role TEXT NOT NULL,
                stage TEXT NOT NULL,
                next_action TEXT NOT NULL DEFAULT '',
                due_date TEXT NOT NULL DEFAULT '',
                revision INTEGER NOT NULL DEFAULT 1,
                submission_key TEXT NOT NULL,
                UNIQUE (user_id, submission_key)
            )
        ''')

    @app.route('/applications', methods=['GET', 'POST'])
    @login_required
    def application_tracker():
        user_id = session['user_id']
        csrf = session.get('application_csrf')
        if not csrf:
            csrf = session['application_csrf'] = secrets.token_urlsafe(24)

        editing = None
        draft = {}
        error = ''
        with closing(get_db()) as db, db:
            if request.method == 'POST':
                submitted_csrf = request.form.get('csrf', '').encode()
                if not secrets.compare_digest(csrf.encode(), submitted_csrf):
                    abort(403)
                action = request.form.get('action')
                if action not in ('create', 'update'):
                    abort(400)
                if action == 'update':
                    editing = request.form.get('application_id', type=int)
                    if not editing or not 0 < editing < 2**63:
                        abort(404)
                    if not db.execute(
                        'SELECT 1 FROM PlacementApplications WHERE user_id=? AND application_id=?',
                        (user_id, editing)
                    ).fetchone():
                        abort(404)
                draft, error = read_application(request.form)
                if not error:
                    if action == 'create':
                        key = request.form.get('submission_key', '')
                        if len(key) != 32 or any(c not in '0123456789abcdef' for c in key):
                            abort(400)
                        db.execute('''
                            INSERT INTO PlacementApplications
                                (user_id, submission_key, company, role, stage, next_action, due_date)
                            VALUES (:user_id, :key, :company, :role, :stage, :next_action, :due_date)
                            ON CONFLICT(user_id, submission_key) DO NOTHING
                        ''', {**draft, 'user_id': user_id, 'key': key})
                    else:
                        revision = request.form.get('revision', type=int)
                        if not revision or not 0 < revision < 2**63:
                            abort(400)
                        updated = db.execute('''
                            UPDATE PlacementApplications
                            SET company=:company, role=:role, stage=:stage, next_action=:next_action,
                                due_date=:due_date, revision=revision+1
                            WHERE user_id=:user_id AND application_id=:application_id AND revision=:revision
                        ''', {**draft, 'user_id': user_id, 'application_id': editing,
                              'revision': revision})
                        if not updated.rowcount:
                            flash('This application changed since you opened it. Review its latest details before editing again.', 'error')
                            return redirect(url_for('application_tracker'))
                    flash('Application saved.', 'success')
                    return redirect(url_for('application_tracker'))
            applications = db.execute('''
                SELECT * FROM PlacementApplications WHERE user_id=?
                ORDER BY stage='Closed', due_date='', due_date, company COLLATE NOCASE, application_id
            ''', (user_id,)).fetchall()
        today = date.today().isoformat()
        active = [entry for entry in applications if entry['stage'] != 'Closed']
        due_count = sum(bool(entry['due_date']) and entry['due_date'] <= today for entry in active)
        return render_template(
            'application_tracker.html', applications=applications, stages=STAGES, today=today,
            active_count=len(active), due_count=due_count, token=csrf, editing=editing,
            draft=draft, error=error, submission_key=secrets.token_hex(16)
        ), 422 if error else 200
