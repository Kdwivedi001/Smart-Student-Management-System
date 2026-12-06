"""Relational schema: SQLAlchemy supports MySQL and local SQLite."""
from datetime import date
from sqlalchemy import (String, Integer, Date, ForeignKey, UniqueConstraint,
                        CheckConstraint, create_engine, event)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = 'users'
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(12), default='student')
    __table_args__ = (CheckConstraint("role IN ('admin','student')"),)

class Student(Base):
    __tablename__ = 'students'
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), unique=True)
    roll: Mapped[str] = mapped_column(String(30), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    course: Mapped[str] = mapped_column(String(100))
    semester: Mapped[int] = mapped_column(Integer)
    __table_args__ = (CheckConstraint('semester BETWEEN 1 AND 12'),)

class Attendance(Base):
    __tablename__ = 'attendance'
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey('students.id', ondelete='CASCADE'), index=True)
    day: Mapped[date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(10))
    __table_args__ = (UniqueConstraint('student_id','day'), CheckConstraint("status IN ('Present','Absent')"))

class Mark(Base):
    __tablename__ = 'marks'
    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey('students.id', ondelete='CASCADE'), index=True)
    subject: Mapped[str] = mapped_column(String(100))
    exam: Mapped[str] = mapped_column(String(100))
    obtained: Mapped[int] = mapped_column(Integer)
    maximum: Mapped[int] = mapped_column(Integer)
    __table_args__ = (UniqueConstraint('student_id','subject','exam'),
                      CheckConstraint('maximum > 0 AND obtained >= 0 AND obtained <= maximum'))

def database(url):
    engine = create_engine(url, pool_pre_ping=True)
    if engine.dialect.name == 'sqlite':
        @event.listens_for(engine, 'connect')
        def enable_fk(conn, _):
            conn.execute('PRAGMA foreign_keys=ON')
    return engine, sessionmaker(bind=engine, expire_on_commit=False)


from datetime import datetime
from sqlalchemy import DateTime, Index


class LoginAttempt(Base):
    __tablename__ = 'login_attempts'
    id: Mapped[int] = mapped_column(primary_key=True)
    ip_key: Mapped[str] = mapped_column(String(64))
    account_key: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime)
    __table_args__ = (Index('ix_attempt_ip_time', 'ip_key', 'created_at'),
                      Index('ix_attempt_account_time', 'account_key', 'created_at'),
                      Index('ix_attempt_time', 'created_at'))


class AuditEvent(Base):
    __tablename__ = 'audit_events'
    id: Mapped[int] = mapped_column(primary_key=True)
    action: Mapped[str] = mapped_column(String(64))
    # Historical IDs deliberately survive deletion of the associated account.
    actor_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    target_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, index=True)
