"""Thin HTTP client the Streamlit pages use to talk to the FastAPI backend.

The access token lives in this browser session's st.session_state. With "Remember me" it is
also kept in a browser cookie (SameSite=Strict, expires with the token) so a page refresh
or a new tab stays signed in; signing out deletes the cookie.
"""

import os

import requests
import streamlit as st

API_BASE_URL = os.getenv("CURANEX_API_URL", "http://127.0.0.1:8000")
TOKEN_KEY = "access_token"
USER_KEY = "current_user"
COOKIE_NAME = "curanex_token"
# Cookie work is queued in session state and done by app.py on the next render (see
# browser_cookie_sync), because a st.rerun() right after sign-in would drop the script.
SET_COOKIE_KEY = "cookie_to_set"
CLEAR_COOKIE_KEY = "cookie_to_clear"


def _headers() -> dict[str, str]:
    token = st.session_state.get(TOKEN_KEY)
    return {"Authorization": f"Bearer {token}"} if token else {}


def sign_out() -> None:
    st.session_state.pop(TOKEN_KEY, None)
    st.session_state.pop(USER_KEY, None)
    st.session_state.pop(SET_COOKIE_KEY, None)
    st.session_state[CLEAR_COOKIE_KEY] = True


def api_request(method: str, path: str, timeout: float = 10, **kwargs):
    """Call the API and return a (data, error_message) pair for the UI."""
    headers = {**_headers(), **kwargs.pop("headers", {})}
    try:
        response = requests.request(
            method, f"{API_BASE_URL}{path}", timeout=timeout, headers=headers, **kwargs
        )
    except requests.Timeout:
        return None, "The backend took too long to respond. Try again."
    except requests.RequestException:
        return None, "Cannot reach the backend. Start the API and try again."

    if response.status_code == 401 and st.session_state.get(TOKEN_KEY):
        sign_out()
        st.rerun()
    if response.status_code == 204:
        return {}, None
    try:
        data = response.json()
    except ValueError:
        data = None
    if not response.ok:
        detail = data.get("detail") if isinstance(data, dict) else None
        if isinstance(detail, list):  # FastAPI validation errors
            detail = "; ".join(item.get("msg", "") for item in detail)
        return None, detail or "The backend could not complete this request."
    return data, None


def _start_session(token: dict, remember: bool) -> str | None:
    st.session_state[TOKEN_KEY] = token["access_token"]
    user, error = api_request("GET", "/auth/me")
    if error:
        sign_out()
        return error
    st.session_state[USER_KEY] = user
    st.session_state.pop(CLEAR_COOKIE_KEY, None)
    if remember:
        st.session_state[SET_COOKIE_KEY] = (token["access_token"], token["expires_in"])
    return None


def sign_in(email: str, password: str, remember: bool = False) -> str | None:
    """Returns an error message, or None on success."""
    token, error = api_request(
        "POST",
        "/auth/token",
        params={"remember": "true"} if remember else None,
        data={"username": email, "password": password},
    )
    if error:
        return error
    return _start_session(token, remember)


def restore_remembered_session() -> None:
    """Sign in from the "Remember me" cookie, once per browser session."""
    if st.session_state.get(TOKEN_KEY) or st.session_state.get("cookie_checked"):
        return
    st.session_state["cookie_checked"] = True
    token = st.context.cookies.get(COOKIE_NAME)
    if not token:
        return
    st.session_state[TOKEN_KEY] = token
    user, error = api_request("GET", "/auth/me")
    if error:
        sign_out()
        return
    st.session_state[USER_KEY] = user


def browser_cookie_sync() -> None:
    """Write or delete the remember-me cookie in the browser (same-origin component)."""
    import streamlit.components.v1 as components

    if st.session_state.pop(CLEAR_COOKIE_KEY, False):
        cookie = f"{COOKIE_NAME}=; Max-Age=0; Path=/; SameSite=Strict"
    elif value := st.session_state.pop(SET_COOKIE_KEY, None):
        token, max_age = value
        cookie = f"{COOKIE_NAME}={token}; Max-Age={int(max_age)}; Path=/; SameSite=Strict"
    else:
        return
    components.html(
        f"<script>try {{ window.parent.document.cookie = {cookie!r}; }} catch (e) {{}}</script>",
        height=0,
    )


def auth_options() -> dict:
    data, error = api_request("GET", "/auth/options")
    if error or not data:
        return {
            "signup_enabled": False,
            "email_delivery": "log",
            "google_enabled": False,
            "apple_enabled": False,
        }
    return data


def register(payload: dict) -> str | None:
    """Returns an error message, or None on success (a code has been emailed)."""
    _, error = api_request("POST", "/auth/register", json=payload)
    return error


def verify_email(email: str, code: str, remember: bool = False) -> str | None:
    token, error = api_request(
        "POST", "/auth/verify-email", json={"email": email, "code": code, "remember": remember}
    )
    if error:
        return error
    return _start_session(token, remember)


def resend_code(email: str, purpose: str) -> str | None:
    _, error = api_request("POST", "/auth/resend-code", json={"email": email, "purpose": purpose})
    return error


def forgot_password(email: str) -> str | None:
    _, error = api_request("POST", "/auth/forgot-password", json={"email": email})
    return error


def reset_password(email: str, code: str, new_password: str) -> str | None:
    _, error = api_request(
        "POST",
        "/auth/reset-password",
        json={"email": email, "code": code, "new_password": new_password},
    )
    return error


def current_user() -> dict | None:
    return st.session_state.get(USER_KEY)


def backend_online() -> bool:
    data, error = api_request("GET", "/health")
    return error is None and bool(data) and data.get("status") == "ok"


def fetch_bytes(path: str) -> bytes | None:
    """Download a binary resource through the UI server (the browser cannot reach the API)."""
    try:
        response = requests.get(f"{API_BASE_URL}{path}", headers=_headers(), timeout=15)
    except requests.RequestException:
        return None
    return response.content if response.ok else None
