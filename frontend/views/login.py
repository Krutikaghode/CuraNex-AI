"""Sign-in page: log in, sign up, email verification and password reset."""

import re

import streamlit as st

from api_client import (
    auth_options,
    backend_online,
    forgot_password,
    register,
    resend_code,
    reset_password,
    sign_in,
    verify_email,
)
from auth_ui import apply_auth_styles, branding_panel
from ui import DISCLAIMER

VIEW = "auth_view"  # login | signup | verify | forgot | reset
EMAIL = "auth_email"
NOTICE = "auth_notice"
REMEMBER = "auth_remember"
MOBILE_PATTERN = re.compile(r"^\+?[0-9][0-9 ()-]{6,18}$")


def go(view: str, notice: str | None = None) -> None:
    st.session_state[VIEW] = view
    if notice:
        st.session_state[NOTICE] = notice
    st.rerun()


def show_notice() -> None:
    if notice := st.session_state.pop(NOTICE, None):
        st.success(notice)


def code_hint(options: dict) -> str:
    if options["email_delivery"] == "log":
        return (
            "No email server is set up, so the code is printed in the terminal running the "
            "API (look for “Email to …”)."
        )
    return "Check your inbox and spam folder."


def tabs(active: str) -> None:
    left, right = st.columns(2)
    if left.button("Login", key="tab_login", use_container_width=True) and active != "login":
        go("login")
    if right.button("Sign Up", key="tab_signup", use_container_width=True) and active != "signup":
        go("signup")


def social_buttons(options: dict) -> None:
    st.markdown('<div class="cnx-or">or</div>', unsafe_allow_html=True)
    for key, name in (("google", "Google"), ("apple", "Apple")):
        enabled = options[f"{key}_enabled"]
        clicked = st.button(
            f"Continue with {name}",
            key=key,
            use_container_width=True,
            disabled=not enabled,
            help=None
            if enabled
            else f"{name} sign-in isn't set up yet. See “Social sign-in” in the README.",
        )
        if clicked:
            st.info(f"{name} sign-in needs the OAuth redirect flow described in the README.")


def login_view(options: dict) -> None:
    st.markdown(
        '<div class="cnx-card-title">Welcome Back!</div>'
        '<div class="cnx-card-sub">Sign in to continue to CuraNex</div>',
        unsafe_allow_html=True,
    )
    show_notice()
    with st.form("login_form", border=False):
        email = st.text_input(
            "Email Address",
            value=st.session_state.get(EMAIL, ""),
            placeholder="Email Address",
            label_visibility="collapsed",
            autocomplete="username",
        )
        password = st.text_input(
            "Password",
            type="password",
            placeholder="Password",
            label_visibility="collapsed",
            autocomplete="current-password",
        )
        left, right = st.columns([1, 1], vertical_alignment="center")
        remember = left.checkbox("Remember me", key=REMEMBER)
        with right:
            forgot = st.form_submit_button("Forgot Password?", key="link_forgot")
        submitted = st.form_submit_button("Log In  →", type="primary", use_container_width=True)

    if forgot:
        st.session_state[EMAIL] = email.strip().lower()
        go("forgot")
    if submitted:
        if not email.strip() or not password:
            st.error("Enter your email and password.")
        else:
            error = sign_in(email.strip(), password, remember=remember)
            if error and "verify your email" in error.lower():
                st.session_state[EMAIL] = email.strip().lower()
                resend_code(email.strip(), "verify")
                go("verify", "Your email isn't verified yet. We've sent you a new code.")
            elif error:
                st.error(error)
            else:
                st.rerun()

    social_buttons(options)
    if options["signup_enabled"]:
        text, link = st.columns([1.35, 1], vertical_alignment="center")
        text.markdown(
            '<div class="cnx-switch">Don\'t have an account?</div>', unsafe_allow_html=True
        )
        if link.button("Sign Up", key="link_signup"):
            go("signup")


def signup_view(options: dict) -> None:
    st.markdown(
        '<div class="cnx-card-title">Create Account</div>'
        '<div class="cnx-card-sub">Join CuraNex in under a minute</div>',
        unsafe_allow_html=True,
    )
    if not options["signup_enabled"]:
        st.info("Registration is turned off here. Ask an admin to create your account.")
        return
    with st.form("signup_form", border=False):
        full_name = st.text_input(
            "Full Name", placeholder="Full Name", label_visibility="collapsed", autocomplete="name"
        )
        email = st.text_input(
            "Email Address",
            placeholder="Email Address",
            label_visibility="collapsed",
            autocomplete="email",
        )
        mobile = st.text_input(
            "Mobile Number",
            placeholder="Mobile Number (e.g. +91 98765 43210)",
            label_visibility="collapsed",
            autocomplete="tel",
        )
        password = st.text_input(
            "Password",
            type="password",
            placeholder="Password (10+ characters, letters and digits)",
            label_visibility="collapsed",
            autocomplete="new-password",
        )
        confirm = st.text_input(
            "Confirm Password",
            type="password",
            placeholder="Confirm Password",
            label_visibility="collapsed",
            autocomplete="new-password",
        )
        accept = st.checkbox("I accept the Terms of Service and Privacy Policy")
        submitted = st.form_submit_button(
            "Create Account  →", type="primary", use_container_width=True
        )
    with st.expander("Read the Terms and Privacy Policy"):
        st.markdown(
            "- CuraNex AI is an educational prototype, **not** a medical device or diagnosis.\n"
            "- Only enter synthetic or de-identified data. Never enter real patient records.\n"
            "- Your account details (name, email, mobile) are stored in this installation's "
            "database and used only to sign you in and send verification codes.\n"
            "- An administrator can deactivate accounts at any time."
        )

    if submitted:
        problems = []
        if len(full_name.strip()) < 2:
            problems.append("Enter your full name.")
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email.strip()):
            problems.append("Enter a valid email address.")
        if not MOBILE_PATTERN.match(mobile.strip()):
            problems.append("Enter a valid mobile number (digits, spaces, + and - only).")
        if len(password) < 10:
            problems.append("Use at least 10 characters for the password.")
        elif password != confirm:
            problems.append("The passwords don't match.")
        if not accept:
            problems.append("Please accept the Terms and Privacy Policy.")
        if problems:
            st.error("\n\n".join(problems))
            return
        error = register(
            {
                "email": email.strip(),
                "full_name": full_name.strip(),
                "mobile": mobile.strip(),
                "password": password,
                "accept_terms": accept,
            }
        )
        if error:
            st.error(error)
            return
        st.session_state[EMAIL] = email.strip().lower()
        go("verify", f"Account created. We've sent a 6-digit code to {email.strip().lower()}.")

    text, link = st.columns([1.5, 1], vertical_alignment="center")
    text.markdown('<div class="cnx-switch">Already have an account?</div>', unsafe_allow_html=True)
    if link.button("Log In", key="link_login"):
        go("login")


def verify_view(options: dict) -> None:
    email = st.session_state.get(EMAIL, "")
    st.markdown(
        '<div class="cnx-card-title">Verify your email</div>'
        f'<div class="cnx-card-sub">Enter the 6-digit code we sent to <b>{email}</b></div>',
        unsafe_allow_html=True,
    )
    show_notice()
    st.caption(code_hint(options))
    with st.form("verify_form", border=False):
        code = st.text_input(
            "Verification Code",
            placeholder="6-digit code",
            max_chars=6,
            label_visibility="collapsed",
            autocomplete="one-time-code",
        )
        submitted = st.form_submit_button(
            "Verify & Continue  →", type="primary", use_container_width=True
        )
    if submitted:
        if not re.fullmatch(r"\d{6}", code.strip()):
            st.error("Enter the 6 digits from the email.")
        else:
            error = verify_email(email, code.strip(), st.session_state.get(REMEMBER, False))
            if error:
                st.error(error)
            else:
                st.session_state.pop(VIEW, None)
                st.rerun()
    left, right = st.columns(2)
    if left.button("Resend code", key="link_resend"):
        error = resend_code(email, "verify")
        if error:
            st.error(error)
        else:
            st.success("A new code is on its way.")
    if right.button("Use a different email", key="link_back_signup"):
        go("signup")


def forgot_view(options: dict) -> None:
    st.markdown(
        '<div class="cnx-card-title">Forgot password?</div>'
        '<div class="cnx-card-sub">We\'ll email you a code to set a new one</div>',
        unsafe_allow_html=True,
    )
    with st.form("forgot_form", border=False):
        email = st.text_input(
            "Email Address",
            value=st.session_state.get(EMAIL, ""),
            placeholder="Email Address",
            label_visibility="collapsed",
        )
        submitted = st.form_submit_button("Send Code  →", type="primary", use_container_width=True)
    if submitted:
        if not email.strip():
            st.error("Enter your email address.")
        else:
            error = forgot_password(email.strip())
            if error:
                st.error(error)
            else:
                st.session_state[EMAIL] = email.strip().lower()
                go("reset", "If that email has an account, we've sent it a code.")
    if st.button("Back to Log In", key="link_back_login"):
        go("login")


def reset_view(options: dict) -> None:
    email = st.session_state.get(EMAIL, "")
    st.markdown(
        '<div class="cnx-card-title">Set a new password</div>'
        f'<div class="cnx-card-sub">For <b>{email}</b></div>',
        unsafe_allow_html=True,
    )
    show_notice()
    st.caption(code_hint(options))
    with st.form("reset_form", border=False):
        code = st.text_input(
            "Verification Code",
            placeholder="6-digit code",
            max_chars=6,
            label_visibility="collapsed",
            autocomplete="one-time-code",
        )
        new_password = st.text_input(
            "New Password",
            type="password",
            placeholder="New Password",
            label_visibility="collapsed",
            autocomplete="new-password",
        )
        confirm = st.text_input(
            "Confirm New Password",
            type="password",
            placeholder="Confirm New Password",
            label_visibility="collapsed",
            autocomplete="new-password",
        )
        submitted = st.form_submit_button(
            "Update Password  →", type="primary", use_container_width=True
        )
    if submitted:
        if not re.fullmatch(r"\d{6}", code.strip()):
            st.error("Enter the 6 digits from the email.")
        elif new_password != confirm:
            st.error("The passwords don't match.")
        else:
            error = reset_password(email, code.strip(), new_password)
            if error:
                st.error(error)
            else:
                go("login", "Password updated. Log in with your new password.")
    left, right = st.columns(2)
    if left.button("Resend code", key="link_resend_reset"):
        error = resend_code(email, "reset")
        if error:
            st.error(error)
        else:
            st.success("A new code is on its way.")
    if right.button("Back to Log In", key="link_back_login2"):
        go("login")


VIEWS = {
    "login": login_view,
    "signup": signup_view,
    "verify": verify_view,
    "forgot": forgot_view,
    "reset": reset_view,
}

view = st.session_state.get(VIEW, "login")
apply_auth_styles(view if view in ("login", "signup") else None)

brand, _, card_column = st.columns([1.12, 0.06, 1], vertical_alignment="center")
with brand:
    st.markdown(branding_panel(), unsafe_allow_html=True)
with card_column:
    with st.container(key="auth_card"):
        if not backend_online():
            st.error("Cannot reach the backend. Start the API and refresh.")
            st.stop()
        options = auth_options()
        if view in ("login", "signup"):
            tabs(view)
        VIEWS.get(view, login_view)(options)
    st.caption(DISCLAIMER)
