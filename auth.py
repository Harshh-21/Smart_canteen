import hashlib
import secrets
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app import models

SESSION_COOKIE = "canteen_session"
SESSION_DURATION = timedelta(hours=12)
REMEMBERED_SESSION_DURATION = timedelta(days=30)
PASSWORD_ITERATIONS = 600_000


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS
    )
    return f"pbkdf2_sha256${PASSWORD_ITERATIONS}${salt.hex()}${password_hash.hex()}"


def verify_password(password: str, encoded_hash: str) -> bool:
    try:
        algorithm, iterations, salt_hex, expected_hash = encoded_hash.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        actual_hash = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations)
        )
        return secrets.compare_digest(actual_hash.hex(), expected_hash)
    except (ValueError, TypeError):
        return False


def hash_session_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(
    db: Session, user_id: int, remember_me: bool
) -> tuple[str, datetime, int | None]:
    token = secrets.token_urlsafe(32)
    duration = REMEMBERED_SESSION_DURATION if remember_me else SESSION_DURATION
    expires_at = datetime.utcnow() + duration
    db.add(
        models.UserSession(
            token_hash=hash_session_token(token),
            user_id=user_id,
            expires_at=expires_at,
        )
    )
    db.commit()
    return token, expires_at, int(duration.total_seconds()) if remember_me else None


def resolve_session_user(db: Session, token: str | None) -> models.User | None:
    if not token:
        return None
    session = db.query(models.UserSession).filter_by(
        token_hash=hash_session_token(token)
    ).first()
    if not session:
        return None
    if session.expires_at <= datetime.utcnow():
        db.delete(session)
        db.commit()
        return None
    return db.get(models.User, session.user_id)
