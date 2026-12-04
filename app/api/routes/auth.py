"""Sign-in, self-registration, password reset and user management."""

import logging

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_admin
from app.core.config import get_settings
from app.core.security import create_access_token
from app.db.models import User
from app.db.session import get_db
from app.schemas.auth import (
    AuthOptions,
    EmailOnly,
    Message,
    RegisterRequest,
    ResendCode,
    ResetPassword,
    Token,
    UserCreate,
    UserOut,
    UserStatusUpdate,
)
from app.services import email_codes
from app.services import users as service

logger = logging.getLogger("curanex.auth")


router = APIRouter(prefix="/auth", tags=["auth"])

# Same reply whether or not the email exists, so these endpoints don't reveal accounts.
GENERIC_CODE_SENT = "If that email has an account, we've sent it a code."


def _token_for(db: Session, user: User, remember: bool) -> dict:
    service.record_login(db, user)
    token, expires_in = create_access_token(user.id, user.role, remember=remember)
    return {"access_token": token, "token_type": "bearer", "expires_in": expires_in}


def _send_quietly(db: Session, user: User, purpose: str) -> None:
    """Send a code; a mail failure or the resend cool-down must not change the response."""
    try:
        email_codes.issue(db, user, purpose)
    except email_codes.TooSoon:
        pass
    except Exception:  # noqa: BLE001 - mail server problems are logged, not shown
        logger.exception("Could not send %s code to user %s", purpose, user.id)


@router.post("/token", response_model=Token)
def login(
    form: OAuth2PasswordRequestForm = Depends(),
    remember: bool = Query(False, description="Keep the session for days instead of an hour"),
    db: Session = Depends(get_db),
) -> dict:
    """OAuth2 password flow: `username` is the email address."""
    user = service.authenticate(db, form.username, form.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _token_for(db, user, remember)


@router.get("/options", response_model=AuthOptions)
def options() -> dict:
    """Public: what the sign-in page should offer."""
    settings = get_settings()
    return {
        "signup_enabled": settings.allow_signup,
        "email_delivery": "smtp" if settings.smtp_host else "log",
    }


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    remember: bool = Query(False, description="Keep the session for days instead of an hour"),
    db: Session = Depends(get_db),
) -> dict:
    """Public self-registration. Creates a clinician and signs them in straight away."""
    if not get_settings().allow_signup:
        raise HTTPException(status_code=403, detail="Registration is turned off. Ask an admin.")
    try:
        user = service.create_user(
            db,
            email=payload.email,
            full_name=payload.full_name,
            password=payload.password,
            mobile=payload.mobile,
            role="clinician",
        )
    except service.DuplicateUserError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    return _token_for(db, user, remember)


@router.post("/resend-code", response_model=Message)
def resend_code(payload: ResendCode, db: Session = Depends(get_db)) -> dict:
    user = service.get_by_email(db, payload.email)
    if user is not None and user.is_active:
        try:
            email_codes.issue(db, user, payload.purpose)
        except email_codes.TooSoon as error:
            raise HTTPException(status_code=429, detail=str(error)) from error
        except Exception:  # noqa: BLE001
            logger.exception("Could not send %s code to user %s", payload.purpose, user.id)
    return {"message": GENERIC_CODE_SENT}


@router.post("/forgot-password", response_model=Message)
def forgot_password(payload: EmailOnly, db: Session = Depends(get_db)) -> dict:
    user = service.get_by_email(db, payload.email)
    if user is not None and user.is_active:
        _send_quietly(db, user, "reset")
    return {"message": GENERIC_CODE_SENT}


@router.post("/reset-password", response_model=Message)
def reset_password(payload: ResetPassword, db: Session = Depends(get_db)) -> dict:
    user = service.get_by_email(db, payload.email)
    if user is None or not user.is_active:
        raise HTTPException(status_code=400, detail="This code has expired. Ask for a new one.")
    try:
        email_codes.consume(db, user, "reset", payload.code)
    except email_codes.CodeError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    service.set_password(db, user.email, payload.new_password)
    # Receiving the code proves the user controls the inbox.
    service.mark_verified(db, user)
    return {"message": "Password updated. You can sign in now."}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> User:
    return user


@router.get("/users", response_model=list[UserOut], dependencies=[Depends(require_admin)])
def list_users(db: Session = Depends(get_db)) -> list[User]:
    return service.list_users(db)


@router.post(
    "/users",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
def create_user(payload: UserCreate, db: Session = Depends(get_db)) -> User:
    try:
        return service.create_user(db, **payload.model_dump())
    except service.DuplicateUserError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error


@router.patch("/users/{user_id}", response_model=UserOut)
def update_user_status(
    user_id: int,
    payload: UserStatusUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> User:
    if user_id == admin.id and not payload.is_active:
        raise HTTPException(status_code=400, detail="You cannot deactivate your own account.")
    user = service.set_active(db, user_id, payload.is_active)
    if user is None:
        raise HTTPException(status_code=404, detail=f"User {user_id} was not found.")
    return user
