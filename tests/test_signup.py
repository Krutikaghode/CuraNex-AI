"""Self-registration, email verification, remember me and password reset."""

import re

import pytest

from app.core.config import get_settings
from app.services import email_codes
from tests.conftest import login

NEW = {
    "email": "New@Example.com",
    "full_name": "New Doc",
    "mobile": "+91 98765 43210",
    "password": "Fresh-pass-123",
}


@pytest.fixture()
def outbox(monkeypatch):
    sent: list[dict] = []
    monkeypatch.setattr(
        email_codes, "send_email", lambda to, subject, body: sent.append({"to": to, "body": body})
    )
    monkeypatch.setattr(get_settings(), "email_code_resend_seconds", 0)
    return sent


def code_in(message: dict) -> str:
    return re.search(r"\b(\d{6})\b", message["body"]).group(1)


def test_options_describe_the_sign_in_page(anon_client):
    assert anon_client.get("/auth/options").json() == {
        "signup_enabled": True,
        "email_delivery": "log",
    }


def test_register_verify_then_sign_in(anon_client, outbox):
    response = anon_client.post("/auth/register", json=NEW)
    assert response.status_code == 201
    assert response.json() == {"email": "new@example.com", "verification_required": True}
    assert len(outbox) == 1 and outbox[0]["to"] == "new@example.com"

    # Right password, but the email isn't confirmed yet.
    blocked = anon_client.post(
        "/auth/token", data={"username": "new@example.com", "password": "Fresh-pass-123"}
    )
    assert blocked.status_code == 403

    verified = anon_client.post(
        "/auth/verify-email", json={"email": "new@example.com", "code": code_in(outbox[0])}
    )
    assert verified.status_code == 200
    headers = {"Authorization": f"Bearer {verified.json()['access_token']}"}
    me = anon_client.get("/auth/me", headers=headers).json()
    assert me["role"] == "clinician" and me["email_verified"] and me["mobile"] == "+91 98765 43210"
    assert anon_client.get("/auth/users", headers=headers).status_code == 403

    headers = login(anon_client, "new@example.com", "Fresh-pass-123")
    assert anon_client.get("/patients", headers=headers).status_code == 200


def test_wrong_codes_are_limited_and_codes_are_single_use(anon_client, outbox):
    anon_client.post("/auth/register", json=NEW)
    good = code_in(outbox[0])
    bad = "000000" if good != "000000" else "111111"
    for left in (4, 3, 2, 1):
        response = anon_client.post("/auth/verify-email", json={"email": NEW["email"], "code": bad})
        assert response.status_code == 400 and f"{left} attempt" in response.json()["detail"]
    anon_client.post("/auth/verify-email", json={"email": NEW["email"], "code": bad})
    locked = anon_client.post("/auth/verify-email", json={"email": NEW["email"], "code": good})
    assert locked.status_code == 400 and "Too many" in locked.json()["detail"]

    # A fresh code works once and replaces the old one.
    assert anon_client.post("/auth/resend-code", json={"email": NEW["email"]}).status_code == 200
    fresh = code_in(outbox[-1])
    ok = anon_client.post("/auth/verify-email", json={"email": NEW["email"], "code": fresh})
    assert ok.status_code == 200
    again = anon_client.post("/auth/verify-email", json={"email": NEW["email"], "code": fresh})
    assert again.status_code == 400


def test_expired_code_is_rejected(anon_client, outbox, monkeypatch):
    monkeypatch.setattr(get_settings(), "email_code_minutes", -1)
    anon_client.post("/auth/register", json=NEW)
    response = anon_client.post(
        "/auth/verify-email", json={"email": NEW["email"], "code": code_in(outbox[0])}
    )
    assert response.status_code == 400 and "expired" in response.json()["detail"]


def test_resend_has_a_cool_down(anon_client, outbox, monkeypatch):
    anon_client.post("/auth/register", json=NEW)
    monkeypatch.setattr(get_settings(), "email_code_resend_seconds", 60)
    assert anon_client.post("/auth/resend-code", json={"email": NEW["email"]}).status_code == 429


@pytest.mark.parametrize(
    "change",
    [
        {"role": "admin"},
        {"accept_terms": True},
        {"mobile": "call me"},
        {"password": "1234567890"},
        {"email": "not-an-email"},
    ],
)
def test_register_rejects_bad_input(anon_client, outbox, change):
    assert anon_client.post("/auth/register", json={**NEW, **change}).status_code == 422
    assert outbox == []


def test_register_rejects_duplicates_and_can_be_turned_off(anon_client, outbox, monkeypatch):
    taken = {**NEW, "email": "doc@example.com"}
    assert anon_client.post("/auth/register", json=taken).status_code == 409
    monkeypatch.setattr(get_settings(), "allow_signup", False)
    assert anon_client.get("/auth/options").json()["signup_enabled"] is False
    assert anon_client.post("/auth/register", json=NEW).status_code == 403


def test_remember_me_issues_a_longer_session(anon_client):
    form = {"username": "doc@example.com", "password": "Doctor-pass-123"}
    short = anon_client.post("/auth/token", data=form).json()["expires_in"]
    long = anon_client.post("/auth/token?remember=true", data=form).json()["expires_in"]
    assert short == 3600 and long == 7 * 86400


def test_forgot_and_reset_password(anon_client, outbox):
    unknown = anon_client.post("/auth/forgot-password", json={"email": "nobody@example.com"})
    known = anon_client.post("/auth/forgot-password", json={"email": "doc@example.com"})
    assert unknown.json() == known.json()  # doesn't reveal which emails exist
    assert len(outbox) == 1

    wrong = anon_client.post(
        "/auth/reset-password",
        json={"email": "doc@example.com", "code": "999999", "new_password": "Brand-new-456"},
    )
    if code_in(outbox[0]) != "999999":
        assert wrong.status_code == 400
    reset = anon_client.post(
        "/auth/reset-password",
        json={
            "email": "doc@example.com",
            "code": code_in(outbox[0]),
            "new_password": "Brand-new-456",
        },
    )
    assert reset.status_code == 200
    login(anon_client, "doc@example.com", "Brand-new-456")
    old = anon_client.post(
        "/auth/token", data={"username": "doc@example.com", "password": "Doctor-pass-123"}
    )
    assert old.status_code == 401


def test_mail_failure_does_not_break_registration(anon_client, monkeypatch):
    def broken(*_args):
        raise OSError("SMTP down")

    monkeypatch.setattr(email_codes, "send_email", broken)
    assert anon_client.post("/auth/register", json=NEW).status_code == 201


@pytest.mark.parametrize("mobile", [None, "", "   "])
def test_mobile_is_optional(anon_client, outbox, mobile):
    body = {k: v for k, v in NEW.items() if k != "mobile"}
    if mobile is not None:
        body["mobile"] = mobile
    assert anon_client.post("/auth/register", json=body).status_code == 201
    code = code_in(outbox[-1])
    token = anon_client.post(
        "/auth/verify-email", json={"email": NEW["email"], "code": code}
    ).json()["access_token"]
    me = anon_client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).json()
    assert me["mobile"] is None
