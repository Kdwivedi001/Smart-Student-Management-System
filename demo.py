"""Local-only demo launcher. Never deploy this development server publicly."""
import secrets
from pathlib import Path
from sqlalchemy import select
from app import create_app
from models import Base, User
from services import account
from seed import seed


def main():
    root = Path(__file__).resolve().parent
    app = create_app({'SECRET_KEY': secrets.token_hex(32),
                      'DATABASE_URL': 'sqlite:///' + (root / 'demo.db').as_posix(),
                      'SESSION_COOKIE_SECURE': False, 'ALLOW_REGISTRATION': True})
    Base.metadata.create_all(app.extensions['student_engine'])
    email = 'admin@demo.test'
    password = secrets.token_urlsafe(18)
    from services import hash_password
    with app.extensions['student_sessions'].begin() as db:
        user = db.scalar(select(User).where(User.email == email))
        if user:
            if user.role != 'admin':
                raise RuntimeError('Reserved demo administrator email is in use.')
            user.password_hash = hash_password(password)
        else:
            account(db, email, password, 'admin')
        seed(db)
    print(f'Local demo: http://127.0.0.1:5000\nAdmin: {email}\nPassword: {password}', flush=True)
    app.run(host='127.0.0.1', port=5000, debug=False, use_reloader=False)


if __name__ == '__main__':
    main()
