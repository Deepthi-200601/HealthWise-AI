import streamlit as st
from security import require_login
from design import setup, navigation, banner

setup(st, "Dashboard")
require_login(st)
navigation(st, "Dashboard")
banner(st)

assistant, care = st.columns(2, gap="medium")
with assistant, st.container(key="assistant"):
    st.subheader(":material/forum: AI Assistant")
    st.write("Explore a health topic or create a seven-day meal plan.")
    if st.button("Ask a question", icon=":material/arrow_forward:", type="primary"):
        st.query_params.update({"page": "chatbot_page"})
        st.switch_page("pages/chatbot_page.py")
with care, st.container(key="care"):
    st.subheader(":material/map: Find Care")
    st.write("Compare nearby hospitals and pharmacies by distance.")
    if st.button("Explore the map", icon=":material/arrow_forward:", type="primary"):
        st.query_params.update({"page": "map_page"})
        st.switch_page("pages/map_page.py")

with st.container(key="tips"):
    st.subheader("Everyday health tips")
    columns = st.columns(3, gap="medium")
    for column, (icon, title, tip) in zip(columns, [
            ("water_drop", "Hydration", "Keep water within reach throughout the day."),
            ("soap", "Hand hygiene", "Wash your hands before preparing food."),
            ("sunny", "Hot weather", "Plan outdoor activities for cooler hours."),
    ]):
        with column:
            st.markdown(f":material/{icon}: **{title}**")
            st.write(tip)
