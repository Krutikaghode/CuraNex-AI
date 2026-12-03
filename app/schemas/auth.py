from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime
    last_login_at: datetime | None
    mobile: str | None = None
    email_verified: bool = True


EMAIL_PATTERN = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


def _check_password(value: str) -> str:
    if value.isdigit() or value.isalpha() or len(set(value)) < 5:
        raise ValueError("Use a mix of letters, digits or symbols.")
    return value


class _NewAccount(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(max_length=254, pattern=EMAIL_PATTERN)
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=10, max_length=128)

    @field_validator("password")
    @classmethod
    def not_trivial(cls, value: str) -> str:
        return _check_password(value)


class RegisterRequest(_NewAccount):
    """Self-registration. There is deliberately no role field: new accounts are clinicians."""

    mobile: str = Field(pattern=r"^\+?[0-9][0-9 ()-]{6,18}$")
    accept_terms: bool

    @field_validator("accept_terms")
    @classmethod
    def must_accept(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Please accept the Terms and Privacy Policy.")
        return value


class RegisterResult(BaseModel):
    email: str
    verification_required: bool


class UserCreate(_NewAccount):
    role: Literal["clinician", "admin"] = "clinician"


class EmailOnly(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(max_length=254)


class ResendCode(EmailOnly):
    purpose: Literal["verify", "reset"] = "verify"


class VerifyEmail(EmailOnly):
    code: str = Field(pattern=r"^\s*\d{6}\s*$")
    remember: bool = False


class ResetPassword(EmailOnly):
    code: str = Field(pattern=r"^\s*\d{6}\s*$")
    new_password: str = Field(min_length=10, max_length=128)

    @field_validator("new_password")
    @classmethod
    def not_trivial(cls, value: str) -> str:
        return _check_password(value)


class Message(BaseModel):
    message: str


class AuthOptions(BaseModel):
    signup_enabled: bool
    email_delivery: Literal["smtp", "log"]
    google_enabled: bool
    apple_enabled: bool


class UserStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: bool
