from design import setup, brand, banner
import time
from security import allowed, valid_email, verify, require_login
import os
import requests
import streamlit as st
import firebase_admin
from firebase_admin import credentials, auth, firestore

# ---- Initialize Firebase once ----
@st.cache_resource
def get_database(path):
    try:
        app = firebase_admin.get_app()
    except ValueError:
        app = firebase_admin.initialize_app(credentials.Certificate(path))
    return firestore.client(app=app)


setup(st, "Sign in")
brand(st)

try:
    db = get_database(os.environ["GOOGLE_APPLICATION_CREDENTIALS"])
    web_key = os.environ["FIREBASE_WEB_API_KEY"]
except Exception:
    st.error("Check Firebase configuration before starting HealthWise AI.")
    st.stop()

# ---- Session State ----
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False


# ---- Landing Page ----
if not st.session_state.logged_in:
    left, right = st.columns([1.15, 1], gap="large", vertical_alignment="center")
    with left:
        banner(st, login=True)
    with right, st.container(key="auth"):
        menu = ["Login", "Register"]
        choice = st.segmented_control("Account access", menu, default="Login", width="stretch", label_visibility="collapsed") or "Login"

        # ---- Registration ----
        if choice == "Register":
            st.subheader("Create an account")
            name = st.text_input("Full Name", max_chars=100).strip()
            email = st.text_input("Email", max_chars=254).strip()
            password = st.text_input("Password", max_chars=128, type="password")
            st.caption("Use 12 to 128 characters. Choose a unique password.")
            confirm_password = st.text_input("Confirm Password", max_chars=128, type="password")

            if st.button("Register", type="primary", width="stretch"):
                if not name or not name.isprintable() or not valid_email(email):
                    st.error("Enter a name and valid email address.")
                elif password != confirm_password or not 12 <= len(password) <= 128 or not password.strip():
                    st.error("Use matching passwords of 12 to 128 characters.")
                elif not allowed("register", email):
                    st.error("Too many attempts. Wait five minutes.")
                else:
                    try:
                        user = auth.create_user(email=email, password=password)
                    except Exception:
                        st.error("Could not confirm registration. Try signing in before registering again.")
                    else:
                        try:
                            db.collection("users").document(user.uid).set({"name": name, "email": email})
                        except Exception:
                            st.warning("Account created, but profile setup could not be confirmed. Sign in and contact support. Do not register again.")
                        else:
                            st.success("Account created successfully! Please login.")

        # ---- Login ----
        if choice == "Login":
            st.subheader("Welcome back")
            email = st.text_input("Email", key="login_email", max_chars=254).strip()
            password = st.text_input("Password", max_chars=128, type="password", key="login_pass")

            if st.button("Login", type="primary", width="stretch"):
                if not valid_email(email) or not 1 <= len(password) <= 128:
                    st.error("Enter a valid email and password.")
                    st.stop()
                if not allowed("login", email):
                    st.error("Too many attempts. Wait five minutes.")
                    st.stop()
                try:
                    response = requests.post(
                        "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword",
                        params={"key": web_key},
                        json={"email": email, "password": password, "returnSecureToken": True},
                        timeout=15, allow_redirects=False,
                    )
                    if response.status_code != 200:
                        raise ValueError
                    result = response.json()
                    token, uid = result["idToken"], result["localId"]
                    verify(auth, token, uid)
                except Exception:
                    st.error("Invalid credentials or sign-in unavailable.")
                    st.stop()
                st.session_state.clear()
                st.session_state.update(logged_in=True, uid=uid, id_token=token,
                                        last_active=time.monotonic())
                st.query_params.update({"page": "dashboard"})
                st.switch_page("pages/dashboard.py")
else:
    require_login(st)
    st.switch_page("pages/dashboard.py")
