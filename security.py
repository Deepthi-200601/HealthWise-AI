"""Server-side controls for the local Streamlit process."""
import hashlib
import re
import time
from threading import Lock

_attempts = {}
_lock = Lock()


def allowed(action, email):
    key = (action, hashlib.sha256(email.casefold().encode()).digest())
    with _lock:
        now = time.monotonic()
        for k in list(_attempts):
            if now - _attempts[k][0] >= 300:
                del _attempts[k]
        for k, limit in ((action, 50), (key, 5 if action == "login" else 3)):
            start, count = _attempts.get(k, (now, 0))
            if count >= limit:
                return False
            _attempts[k] = (start, count + 1)
        return True


def valid_email(value):
    return len(value) <= 254 and re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value)


def private_input(value):
    return bool(re.search(r"\S+@\S+|(?:\d[ .()+-]*){9,}|\x00", value))


def verify(auth, token, uid):
    if not isinstance(uid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", uid) or not token:
        raise ValueError
    claims = auth.verify_id_token(token, check_revoked=True)
    if claims["uid"] != uid or claims["sub"] != uid or claims["exp"] <= time.time():
        raise ValueError


def require_login(st):
    from firebase_admin import auth
    state = st.session_state
    try:
        if not state.get("logged_in") or time.monotonic() - state["last_active"] >= 1800:
            raise ValueError
        verify(auth, state["id_token"], state["uid"])
    except Exception:
        state.clear()
        st.warning("Session expired or unavailable. Please sign in again from Home.")
        st.stop()
    state.last_active = time.monotonic()
