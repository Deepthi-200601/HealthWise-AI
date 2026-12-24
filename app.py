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


# ---- Page Config ----
st.set_page_config(page_title="HealthWise AI", page_icon="💜", layout="wide", initial_sidebar_state="collapsed")
st.markdown("<style> section[data-testid='stSidebar'] {display: none;} </style>", unsafe_allow_html=True)

try:
    db = get_database(os.environ["GOOGLE_APPLICATION_CREDENTIALS"])
    web_key = os.environ["FIREBASE_WEB_API_KEY"]
except Exception:
    st.error("Check Firebase configuration before starting HealthWise AI.")
    st.stop()

# ---- Session State ----
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'user_email' not in st.session_state:
    st.session_state.user_email = None

# ---- Landing Page ----
if not st.session_state.logged_in:
    st.title("💜 Welcome to HealthWise AI")
    st.subheader("Your AI-powered health awareness companion")

    menu = ["Login", "Register"]
    choice = st.radio("Menu", menu, horizontal=True)

    # ---- Registration ----
    if choice == "Register":
        st.subheader("📝 Create a new account")
        name = st.text_input("Full Name")
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        confirm_password = st.text_input("Confirm Password", type="password")

        if st.button("Register"):
            if password != confirm_password:
                st.error("Passwords do not match!")
            else:
                try:
                    user = auth.create_user(email=email, password=password)
                    db.collection("users").document(user.uid).set({"name": name, "email": email})
                    st.success("✅ Account created successfully! Please login.")
                except Exception:
                    st.error("Request failed. Check your inputs and service configuration.")

    # ---- Login ----
    if choice == "Login":
        st.subheader("🔑 Login to your account")
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_pass")

        if st.button("Login"):
            try:
                response = requests.post(
                    "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword",
                    params={"key": web_key},
                    json={"email": email, "password": password, "returnSecureToken": True},
                    timeout=15, allow_redirects=False,
                )
                if response.status_code != 200 or not response.json().get("idToken"):
                    st.error("Invalid credentials or sign-in unavailable.")
                    st.stop()
                st.session_state.logged_in = True
                st.session_state.user_email = email
                st.success(f"✅ Logged in as {email}")
                st.query_params.update({"page": "dashboard"})
                st.switch_page("pages/dashboard.py")
            except Exception:
                st.error("Invalid credentials")
else:
    st.info("✅ You are already logged in. Redirecting to Dashboard...")
    st.switch_page("pages/dashboard.py")
