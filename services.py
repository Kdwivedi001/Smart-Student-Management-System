"""Validation, password hashing, attendance, marks and student operations."""
import hashlib
import hmac
import secrets
import re
from datetime import date
from sqlalchemy import select, func, case
from models import User, Student, Attendance, Mark


def hash_password(password):
    salt = secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=32768, r=8, p=1, maxmem=64*1024*1024)
    return f'scrypt${salt}${digest.hex()}'


def verify_password(password, stored):
    try:
        kind, salt, digest = stored.split('$')
        if kind != 'scrypt' or len(password) > 128:
            return False
        actual = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=32768, r=8, p=1, maxmem=64*1024*1024)
        return hmac.compare_digest(actual.hex(), digest)
    except (ValueError, AttributeError):
        return False


def required(data, key, maxlen):
    val = str(data.get(key, '')).strip()
    if not val or len(val) > maxlen:
        raise ValueError(f'{key.title()} is required (max {maxlen} characters).')
    return val


def integer(data, key, low, high):
    try:
        value = int(data.get(key, ''))
    except (TypeError, ValueError):
        raise ValueError(f'{key.title()} must be a whole number.') from None
    if not low <= value <= high:
        raise ValueError(f'{key.title()} must be between {low} and {high}.')
    return value


def account(db, email, password, role='student'):
    email = email.strip().lower()
    if len(email) > 254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email):
        raise ValueError('Enter a valid email address.')
    if not 8 <= len(password) <= 128:
        raise ValueError('Password must contain 8–128 characters.')
    if role not in ('student','admin'):
        raise ValueError('Invalid role.')
    if db.scalar(select(User).where(User.email == email)):
        raise ValueError('Email is already registered.')
    user = User(email=email, password_hash=hash_password(password), role=role)
    db.add(user)
    db.flush()
    return user


def profile_data(data):
    return dict(roll=required(data, 'roll', 30).upper(), name=required(data, 'name', 100),
                course=required(data, 'course', 100), semester=integer(data, 'semester', 1, 12))


def register(db, data):
    fields = profile_data(data)
    if db.scalar(select(Student).where(Student.roll == fields['roll'])):
        raise ValueError('Roll number already exists.')
    user = account(db, required(data, 'email', 254), str(data.get('password','')))
    student = Student(user_id=user.id, **fields)
    db.add(student)
    db.flush()
    return student


def update_student(db, student, data):
    fields = profile_data(data)
    other = db.scalar(select(Student).where(Student.roll == fields['roll'], Student.id != student.id))
    if other:
        raise ValueError('Roll number already exists.')
    for key, value in fields.items():
        setattr(student, key, value)


def save_attendance(db, student_id, data):
    try:
        day = date.fromisoformat(str(data.get('day','')))
    except ValueError:
        raise ValueError('Enter a valid attendance date.') from None
    if day > date.today():
        raise ValueError('Attendance cannot be in the future.')
    status = data.get('status')
    if status not in ('Present','Absent'):
        raise ValueError('Invalid attendance status.')
    record = db.scalar(select(Attendance).where(Attendance.student_id == student_id, Attendance.day == day))
    if record is None:
        record = Attendance(student_id=student_id, day=day, status=status)
        db.add(record)
    else:
        record.status = status
    return record


def save_mark(db, student_id, data):
    subject = required(data, 'subject', 100).upper()
    exam = required(data, 'exam', 100).upper()
    maximum = integer(data, 'maximum', 1, 10000)
    obtained = integer(data, 'obtained', 0, maximum)
    record = db.scalar(select(Mark).where(Mark.student_id == student_id, Mark.subject == subject, Mark.exam == exam))
    if record is None:
        record = Mark(student_id=student_id, subject=subject, exam=exam, obtained=obtained, maximum=maximum)
        db.add(record)
    else:
        record.obtained, record.maximum = obtained, maximum
    return record


def summaries(db, student_id=None):
    """Aggregate in SQL, with separate subqueries to avoid a multiplied join."""
    att = select(Attendance.student_id.label('sid'), func.count().label('total'),
                 func.sum(case((Attendance.status == 'Present',1), else_=0)).label('present')).group_by(Attendance.student_id).subquery()
    marks = select(Mark.student_id.label('sid'), func.sum(Mark.obtained).label('obtained'),
                   func.sum(Mark.maximum).label('maximum'), func.count().label('exam_count')).group_by(Mark.student_id).subquery()
    stmt = select(Student, att.c.total, att.c.present, marks.c.obtained, marks.c.maximum, marks.c.exam_count).outerjoin(att, Student.id == att.c.sid).outerjoin(marks, Student.id == marks.c.sid).order_by(Student.roll)
    if student_id is not None:
        stmt = stmt.where(Student.id == student_id)
    output = []
    for s, total, present, obtained, maximum, count in db.execute(stmt):
        attendance = 100 * int(present or 0) / int(total) if total else None
        score = 100 * int(obtained or 0) / int(maximum) if maximum else None
        grade = next((g for threshold,g in [(90,'A+'),(80,'A'),(70,'B'),(60,'C'),(40,'D'),(0,'F')] if score >= threshold), 'F') if score is not None else 'N/A'
        output.append(dict(id=s.id, roll=s.roll, name=s.name, course=s.course, semester=s.semester,
                           total=int(total or 0), present=int(present or 0), obtained=int(obtained or 0), maximum=int(maximum or 0),
                           exam_count=int(count or 0), attendance=round(attendance,2) if attendance is not None else None,
                           score=round(score,2) if score is not None else None, grade=grade,
                           result=('Pass' if score >= 40 else 'Fail') if score is not None else 'Pending'))
    return output
