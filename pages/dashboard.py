import streamlit as st

# ---- Check Login State ----
if 'logged_in' not in st.session_state or not st.session_state.logged_in:
    st.warning("⚠️ Please login first from the Home page!")
    st.stop()

st.set_page_config(page_title="Dashboard", page_icon="💜", initial_sidebar_state="collapsed")
st.markdown("<style> section[data-testid='stSidebar'] {display: none;} </style>", unsafe_allow_html=True)

st.title("💜 User Dashboard")
st.markdown("### 🚀 Quick Actions")

# ---- Two Buttons Side by Side ----
col1, col2 = st.columns(2)

with col1:
    if st.button("🤖 Open Chatbot"):
        st.query_params.update({"page": "chatbot_page"})
        st.switch_page("pages/chatbot_page.py")

with col2:
    if st.button("🗺️ Open Maps"):
        st.query_params.update({"page": "map_page"})
        st.switch_page("pages/map_page.py")

st.markdown("---")

# ---- Latest Updates Section ----
st.subheader("📰 Latest Health Updates & Alerts")
st.info("⚠️ Example Alert: Dengue cases are rising — use mosquito nets and avoid stagnant water.")
st.success("💡 Example Tip: Maintain hand hygiene to prevent seasonal flu spread.")
st.warning("🌡️ Example Alert: Heatwave expected — stay hydrated!")

st.markdown("---")

# ---- Logout ----
if st.button("🚪 Logout"):
    st.session_state.clear()
    st.success("✅ Logged out successfully! Returning to Home page...")
    st.switch_page("app.py")
