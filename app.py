"""Flask application factory and HTTP routes."""
import os
import secrets
import hmac
from datetime import date, timedelta
from functools import wraps
import click
from dotenv import load_dotenv
from flask import (Flask, request, session, g, render_template, redirect, url_for,
                   flash, abort, send_file)
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from models import Base, User, Student, Attendance, Mark, AuditEvent, database
from services import (account, register, verify_password, update_student,
                      save_attendance, save_mark, summaries)
from analytics import insights
from reports import make_report
from security import audit, fingerprint, login_allowed, record_failure


def create_app(config=None):
    load_dotenv()
    app = Flask(__name__)
    app.config.update(SECRET_KEY=os.getenv('SECRET_KEY'), DATABASE_URL=os.getenv('DATABASE_URL','sqlite:///students.db'),
                      ALLOW_REGISTRATION=os.getenv("ALLOW_REGISTRATION", "1") == "1",
                      SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
                      SESSION_COOKIE_SECURE=os.getenv('COOKIE_SECURE','0') == '1',
                      PERMANENT_SESSION_LIFETIME=timedelta(hours=8), MAX_CONTENT_LENGTH=64*1024)
    if config:
        app.config.update(config)
    if not app.config['SECRET_KEY'] or app.config['SECRET_KEY'].startswith('replace-with') or len(app.config['SECRET_KEY']) < 32:
        raise RuntimeError('Set SECRET_KEY to a random value of at least 32 characters in .env.')
    engine, factory = database(app.config['DATABASE_URL'])
    app.extensions['student_engine'] = engine
    app.extensions['student_sessions'] = factory

    @app.before_request
    def prepare():
        g.db = factory()
        if request.endpoint == 'health':
            return None
        g.user = g.db.get(User, session.get('uid')) if session.get('uid') else None
        if request.method == 'POST':
            token = session.get('csrf','')
            if not token or not hmac.compare_digest(token.encode(), request.form.get('csrf','').encode()):
                abort(400, 'Invalid or expired form token. Refresh the page.')

    @app.teardown_request
    def close_db(_):
        if 'db' in g:
            g.db.close()

    @app.after_request
    def headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Referrer-Policy'] = 'same-origin'
        response.headers['Content-Security-Policy'] = "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        response.headers['Cache-Control'] = 'no-store'
        if app.config['SESSION_COOKIE_SECURE']:
            response.headers['Strict-Transport-Security'] = 'max-age=31536000'
        return response

    @app.context_processor
    def context():
        if 'csrf' not in session:
            session['csrf'] = secrets.token_urlsafe(32)
        return dict(csrf=session['csrf'], today=date.today().isoformat())

    def protected(role=None):
        def decorate(fn):
            @wraps(fn)
            def wrapper(*args, **kwargs):
                if g.user is None:
                    return redirect(url_for('login'))
                if role and g.user.role != role:
                    abort(403)
                return fn(*args, **kwargs)
            return wrapper
        return decorate

    def commit(action, event=None, target_id=None):
        try:
            action()
            if event:
                audit(g.db, event, g.user.id if g.user else None, target_id)
            g.db.commit()
            return True
        except ValueError as exc:
            g.db.rollback()
            flash(str(exc), 'error')
        except IntegrityError:
            g.db.rollback()
            flash('Duplicate or invalid record. Check the entered values.', 'error')
        return False

    def student_or_404(sid):
        student = g.db.get(Student, sid)
        if not student:
            abort(404)
        if g.user.role != 'admin' and student.user_id != g.user.id:
            abort(403)
        return student

    @app.get('/healthz')
    def health():
        try:
            g.db.execute(text('SELECT 1'))
            return {'status': 'ok'}
        except Exception:
            app.logger.exception('Database health check failed')
            return {'status': 'unavailable'}, 503

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(429)
    @app.errorhandler(500)
    def error_page(error):
        return render_template('error.html', status=error.code, message=error.name), error.code

    @app.get('/')
    def home():
        return redirect(url_for('dashboard' if g.user else 'login'))

    @app.route('/register', methods=['GET','POST'])
    def signup():
        if not app.config['ALLOW_REGISTRATION']:
            abort(403)
        if g.user:
            return redirect(url_for('dashboard'))
        if request.method == 'POST' and commit(lambda: register(g.db, request.form), 'student.register'):
            flash('Registration complete. Sign in to continue.', 'success')
            return redirect(url_for('login'))
        return render_template('auth.html', mode='register')

    @app.route('/login', methods=['GET','POST'])
    def login():
        if g.user:
            return redirect(url_for('dashboard'))
        if request.method == 'POST':
            email = request.form.get('email','').strip().lower()
            ip_key = fingerprint(app.config['SECRET_KEY'], request.remote_addr or 'unknown')
            account_key = fingerprint(app.config['SECRET_KEY'], email)
            if not login_allowed(g.db, ip_key, account_key):
                return render_template('error.html', status=429, message='Too many sign-in attempts. Try again in 15 minutes.'), 429, {'Retry-After': '900'}
            user = g.db.scalar(select(User).where(User.email == email))
            if user and verify_password(request.form.get('password',''),user.password_hash):
                audit(g.db, 'auth.login', user.id)
                g.db.commit()
                session.clear()
                session['uid'] = user.id
                session.permanent = True
                return redirect(url_for('dashboard'))
            record_failure(g.db, ip_key, account_key)
            g.db.commit()
            flash('Invalid email or password.', 'error')
        return render_template('auth.html', mode='login')

    @app.post('/logout')
    @protected()
    def logout():
        audit(g.db, 'auth.logout', g.user.id)
        g.db.commit()
        session.clear()
        return redirect(url_for('login'))

    @app.get('/dashboard')
    @protected()
    def dashboard():
        if g.user.role == 'student':
            student = g.db.scalar(select(Student).where(Student.user_id == g.user.id))
            if not student:
                abort(404)
            return redirect(url_for('student_detail', sid=student.id))
        rows = summaries(g.db)
        advice = insights(rows)
        scores = [r['score'] for r in rows if r['score'] is not None]
        attendance = [r['attendance'] for r in rows if r['attendance'] is not None]
        return render_template('dashboard.html', rows=rows, advice=advice,
                               avg_score=round(sum(scores)/len(scores),1) if scores else None,
                               avg_attendance=round(sum(attendance)/len(attendance),1) if attendance else None,
                               support=sum(x['needs_support'] for x in advice.values()),
                               passed=sum(r['result']=='Pass' for r in rows), failed=sum(r['result']=='Fail' for r in rows))

    @app.route('/students/new', methods=['GET','POST'])
    @protected('admin')
    def student_new():
        if request.method == 'POST' and commit(lambda: register(g.db, request.form), 'student.create'):
            flash('Student created.', 'success')
            return redirect(url_for('dashboard'))
        return render_template('auth.html', mode='new')

    @app.get('/students/<int:sid>')
    @protected()
    def student_detail(sid):
        student = student_or_404(sid)
        rows = summaries(g.db)
        row = next(r for r in rows if r['id'] == sid)
        attendance = g.db.scalars(select(Attendance).where(Attendance.student_id==sid).order_by(Attendance.day.desc())).all()
        marks = g.db.scalars(select(Mark).where(Mark.student_id==sid).order_by(Mark.exam, Mark.subject)).all()
        return render_template('student.html', student=student, row=row, advice=insights(rows)[sid], attendance=attendance, marks=marks)

    @app.post('/students/<int:sid>/edit')
    @protected('admin')
    def student_edit(sid):
        student = student_or_404(sid)
        if commit(lambda: update_student(g.db, student, request.form), 'student.update', sid):
            flash('Profile updated.', 'success')
        return redirect(url_for('student_detail', sid=sid))

    @app.post('/students/<int:sid>/delete')
    @protected('admin')
    def student_delete(sid):
        student = student_or_404(sid)
        user = g.db.get(User, student.user_id)
        if commit(lambda: g.db.delete(user), 'student.delete', sid):
            flash('Student and associated records deleted.', 'success')
        return redirect(url_for('dashboard'))

    @app.post('/students/<int:sid>/attendance')
    @protected('admin')
    def attendance_save(sid):
        student_or_404(sid)
        if commit(lambda: save_attendance(g.db, sid, request.form), 'attendance.save', sid):
            flash('Attendance saved.', 'success')
        return redirect(url_for('student_detail', sid=sid))

    @app.post('/students/<int:sid>/marks')
    @protected('admin')
    def mark_save(sid):
        student_or_404(sid)
        if commit(lambda: save_mark(g.db, sid, request.form), 'marks.save', sid):
            flash('Marks saved.', 'success')
        return redirect(url_for('student_detail', sid=sid))

    @app.post('/students/<int:sid>/<kind>/<int:record_id>/delete')
    @protected('admin')
    def record_delete(sid, kind, record_id):
        student_or_404(sid)
        model = {'attendance': Attendance, 'marks': Mark}.get(kind)
        if model is None:
            abort(404)
        record = g.db.get(model, record_id)
        if not record or record.student_id != sid:
            abort(404)
        if commit(lambda: g.db.delete(record), f'{kind}.delete', sid):
            flash('Record deleted.', 'success')
        return redirect(url_for('student_detail', sid=sid))

    def export(sid=None):
        if sid is not None:
            student_or_404(sid)
        rows = summaries(g.db)
        advice = insights(rows)
        att = select(Student.roll, Attendance.day, Attendance.status).join(Attendance, Student.id==Attendance.student_id).order_by(Student.roll, Attendance.day)
        marks = select(Student.roll, Mark.subject, Mark.exam, Mark.obtained, Mark.maximum).join(Mark, Student.id==Mark.student_id).order_by(Student.roll, Mark.exam, Mark.subject)
        if sid is not None:
            student_or_404(sid)
            rows = [r for r in rows if r['id']==sid]
            att, marks = att.where(Student.id==sid), marks.where(Student.id==sid)
        workbook = make_report(rows, advice, g.db.execute(att).all(), g.db.execute(marks).all())
        audit(g.db, 'report.export', g.user.id, sid)
        g.db.commit()
        return send_file(workbook, as_attachment=True, download_name='student-report.xlsx' if sid else 'all-students.xlsx', mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

    @app.get('/reports/all.xlsx')
    @protected('admin')
    def report_all():
        return export()

    @app.get('/reports/<int:sid>.xlsx')
    @protected()
    def report_student(sid):
        return export(sid)

    @app.get('/audit')
    @protected('admin')
    def audit_log():
        events = g.db.scalars(select(AuditEvent).order_by(AuditEvent.id.desc()).limit(200)).all()
        return render_template('audit.html', events=events)

    @app.cli.command('init-db')
    def init_db():
        Base.metadata.create_all(engine)
        click.echo('Database tables created.')

    @app.cli.command('create-admin')
    @click.option('--email', prompt=True)
    @click.password_option(confirmation_prompt=True)
    def create_admin(email, password):
        with factory.begin() as db:
            try:
                account(db, email, password, 'admin')
            except ValueError as exc:
                raise click.ClickException(str(exc)) from exc
        click.echo('Administrator created.')

    @app.cli.command('seed-demo')
    def seed_demo():
        from seed import seed
        with factory.begin() as db:
            count = seed(db)
        click.echo(f'{count} demo students added. Demo password: DemoOnly123!')

    return app
