from base64 import b64encode
"""Static local artwork and shared Streamlit components."""
from pathlib import Path


ASSETS = Path(__file__).with_name("assets")
LOGO = ASSETS / "healthwise.png"
MARK = b64encode(LOGO.read_bytes()).decode("ascii")
HILLS = b64encode((ASSETS / "sunrise.svg").read_bytes()).decode("ascii")


def setup(st, title):
    st.set_page_config(page_title=title + " | HealthWise AI", page_icon=str(LOGO),
                       layout="wide", initial_sidebar_state="collapsed")
    st.html(Path(__file__).with_name("healthwise.css"))


def brand(st):
    st.html(f"""<div class="hw-brand"><img width="40" height="40" alt=""
    src="data:image/png;base64,{MARK}">HealthWise AI</div>""")


def banner(st, login=False):
    title, subtitle = (("Your health, in focus", "Ask health questions, plan meals and find care nearby.")
                       if login else ("Welcome back", "What would you like to explore today?"))
    st.html(f"""<section class="hw-hero {'hw-tall' if login else ''}">
    <div><h1>{title}</h1><p>{subtitle}</p></div>
    <img alt="" src="data:image/svg+xml;base64,{HILLS}"></section>""")


def navigation(st, current):
    with st.container(horizontal=True, vertical_alignment="center"):
        with st.container(width="stretch"):
            brand(st)
        if current != "Dashboard" and st.button("Back to Dashboard", icon=":material/arrow_back:"):
            st.query_params.update({"page": "dashboard"})
            st.switch_page("pages/dashboard.py")
        if current == "Dashboard" and st.button("Logout", icon=":material/logout:"):
            st.session_state.clear()
            st.query_params.clear()
            st.switch_page("app.py")
