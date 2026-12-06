"""Database-backed login throttling and append-only application audit events."""
import hashlib
import hmac
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, select

from models import AuditEvent, LoginAttempt


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def fingerprint(secret, value):
    return hmac.new(secret.encode(), value.encode(), hashlib.sha256).hexdigest()


def login_allowed(db, ip_key, account_key, now=None):
    now = now or utc_now()
    cutoff = now - timedelta(minutes=15)
    ip_count = db.scalar(select(func.count()).select_from(LoginAttempt).where(
        LoginAttempt.ip_key == ip_key, LoginAttempt.created_at >= cutoff))
    account_count = db.scalar(select(func.count()).select_from(LoginAttempt).where(
        LoginAttempt.account_key == account_key, LoginAttempt.created_at >= cutoff))
    return ip_count < 30 and account_count < 5


def record_failure(db, ip_key, account_key, now=None):
    now = now or utc_now()
    db.execute(delete(LoginAttempt).where(LoginAttempt.created_at < now - timedelta(days=1)))
    db.add(LoginAttempt(ip_key=ip_key, account_key=account_key, created_at=now))


def audit(db, action, actor_id=None, target_id=None):
    db.add(AuditEvent(action=action, actor_id=actor_id, target_id=target_id, created_at=utc_now()))
