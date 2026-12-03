"""Six-digit one-time codes for email verification and password reset.

Codes are stored as HMAC hashes, expire after a few minutes, allow a limited number of
guesses, and are single use. Issuing a new code invalidates older ones for the same purpose.
"""

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import EmailCode, User
from app.services.mailer import send_email

SUBJECTS = {
    "verify": "Your CuraNex verification code",
    "reset": "Your CuraNex password reset code",
}
INTROS = {
    "verify": "Use this code to confirm your email address and finish creating your account:",
    "reset": "Use this code to set a new password for your CuraNex account:",
}


class CodeError(ValueError):
    pass


class TooSoon(CodeError):
    pass


def _hash(user_id: int, purpose: str, code: str) -> str:
    key = get_settings().jwt_secret.encode()
    return hmac.new(key, f"{user_id}:{purpose}:{code}".encode(), hashlib.sha256).hexdigest()


def _aware(moment: datetime) -> datetime:
    # SQLite returns naive datetimes; treat them as UTC.
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def issue(db: Session, user: User, purpose: str) -> None:
    """Create a code, invalidate older ones and email it. Raises TooSoon if asked too often."""
    settings = get_settings()
    now = datetime.now(UTC)
    latest = db.scalar(
        select(EmailCode)
        .where(EmailCode.user_id == user.id, EmailCode.purpose == purpose)
        .order_by(EmailCode.id.desc())
        .limit(1)
    )
    if latest is not None:
        wait = (
            settings.email_code_resend_seconds - (now - _aware(latest.created_at)).total_seconds()
        )
        if wait > 0:
            raise TooSoon(f"Please wait {int(wait) + 1} seconds before asking for another code.")

    db.execute(
        update(EmailCode)
        .where(
            EmailCode.user_id == user.id,
            EmailCode.purpose == purpose,
            EmailCode.used_at.is_(None),
        )
        .values(used_at=now)
    )
    code = f"{secrets.randbelow(1_000_000):06d}"
    db.add(
        EmailCode(
            user_id=user.id,
            purpose=purpose,
            code_hash=_hash(user.id, purpose, code),
            attempts=0,
            created_at=now,
            expires_at=now + timedelta(minutes=settings.email_code_minutes),
        )
    )
    db.commit()
    send_email(
        user.email,
        SUBJECTS[purpose],
        f"Hi {user.full_name},\n\n{INTROS[purpose]}\n\n    {code}\n\n"
        f"It expires in {settings.email_code_minutes} minutes. If you didn't ask for this, "
        "you can ignore this email.\n\nCuraNex AI",
    )


def consume(db: Session, user: User, purpose: str, code: str) -> None:
    """Accept the code once, or raise CodeError with a message safe to show the user."""
    settings = get_settings()
    now = datetime.now(UTC)
    record = db.scalar(
        select(EmailCode)
        .where(
            EmailCode.user_id == user.id,
            EmailCode.purpose == purpose,
            EmailCode.used_at.is_(None),
        )
        .order_by(EmailCode.id.desc())
        .limit(1)
    )
    if record is None or _aware(record.expires_at) < now:
        raise CodeError("This code has expired. Ask for a new one.")
    if record.attempts >= settings.email_code_max_attempts:
        raise CodeError("Too many wrong attempts. Ask for a new code.")
    if not hmac.compare_digest(record.code_hash, _hash(user.id, purpose, code.strip())):
        record.attempts += 1
        db.commit()
        left = settings.email_code_max_attempts - record.attempts
        raise CodeError(
            f"That code isn't right. {left} attempt{'s' if left != 1 else ''} left."
            if left
            else "Too many wrong attempts. Ask for a new code."
        )
    record.used_at = now
    db.commit()
