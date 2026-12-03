import streamlit as st

from api_client import backend_online, register, sign_in, signup_enabled
from ui import DISCLAIMER

CREATE, SIGN_IN = "Create account", "Sign in"
MODE_KEY = "login_mode"

st.markdown('<div class="main-title">💙 CuraNex AI</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="subtitle">Create an account or sign in to continue</div>',
    unsafe_allow_html=True,
)
st.write("")

_, middle, _ = st.columns([1, 2, 1])
with middle:
    online = backend_online()
    if not online:
        st.error("Cannot reach the backend. Start the API and refresh.")
    can_register = online and signup_enabled()

    mode = SIGN_IN
    if can_register:
        # A successful registration switches the page to sign-in with the email filled in.
        if st.session_state.pop("switch_to_sign_in", False):
            st.session_state[MODE_KEY] = SIGN_IN
        mode = st.radio(
            "Mode",
            [CREATE, SIGN_IN],
            key=MODE_KEY,
            horizontal=True,
            label_visibility="collapsed",
        )

    if mode == CREATE:
        with st.form("register"):
            full_name = st.text_input("Full name", autocomplete="name")
            email = st.text_input("Email", autocomplete="email")
            password = st.text_input(
                "Password (at least 10 characters, mix letters and digits)",
                type="password",
                autocomplete="new-password",
            )
            confirm = st.text_input("Repeat password", type="password", autocomplete="new-password")
            submitted = st.form_submit_button("Create account", use_container_width=True)
        if submitted:
            if not full_name.strip() or not email.strip() or not password:
                st.error("Fill in your name, email and password.")
            elif password != confirm:
                st.error("The passwords don't match.")
            else:
                error = register(email.strip(), full_name.strip(), password)
                if error:
                    if "pattern" in error:
                        error = "Enter a valid email address."
                    st.error(error)
                else:
                    st.session_state["registered_email"] = email.strip().lower()
                    st.session_state["switch_to_sign_in"] = True
                    st.rerun()
        st.caption("New accounts get the clinician role. An admin can manage users in Settings.")
    else:
        registered = st.session_state.get("registered_email")
        if registered:
            st.success("Account created. Sign in with your new password.")
        with st.form("login"):
            email = st.text_input("Email", value=registered or "", autocomplete="username")
            password = st.text_input("Password", type="password", autocomplete="current-password")
            submitted = st.form_submit_button("Sign in", use_container_width=True)
        if submitted:
            error = sign_in(email.strip(), password)
            if error:
                st.error(error)
            else:
                st.session_state.pop("registered_email", None)
                st.rerun()
        if not can_register and online:
            st.caption("No account yet? Ask an admin to create one in Settings.")
    st.caption(DISCLAIMER)
