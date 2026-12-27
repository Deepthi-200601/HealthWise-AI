from design import setup, navigation
from security import require_login, private_input
import csv
import os
import re
import streamlit as st
import requests
import pandas as pd


def show_meal_plan(answer):
    columns = ["Day", "Breakfast", "Lunch", "Dinner", "Snacks"]
    days = {}
    intro = []
    in_table = False
    for line in answer.splitlines():
        text = line.strip()
        if text.startswith("```"):
            continue
        if not re.match(r"^\|?\s*[*_]*day\b", text, re.I) or not ("," in text or "|" in text):
            if not in_table:
                intro.append(line)
            continue
        try:
            if "|" in text:
                cells = text.removeprefix("|").removesuffix("|").split("|")
            else:
                cells = next(csv.reader([text], skipinitialspace=True, strict=True))
        except csv.Error:
            continue
        label = cells[0].strip(" *_")
        if label.lower() == "day":
            in_table = True
            continue
        match = re.fullmatch(r"day\s+(\d+)", label, re.I)
        if not match:
            if not in_table:
                intro.append(line)
            continue
        in_table = True
        day = match.group(1)
        meals = [cell.strip() for cell in cells[1:]]
        if re.fullmatch(r"[1-7]", day) and len(meals) == 4 and all(meals):
            days.setdefault(day, [f"Day {day}", *meals])

    if not days:
        st.subheader("Assistant response")
        st.markdown(answer)
        return
    summary = "\n".join(intro).strip()
    if summary:
        st.subheader("Awareness and prevention")
        st.markdown(summary)
    st.markdown("### Seven-day meal plan")
    if len(days) < 7:
        st.warning(f"Only {len(days)} of 7 days had complete meal details. Showing those days only.")
    st.table(pd.DataFrame([days[d] for d in sorted(days)], columns=columns))

setup(st, "AI Assistant")
require_login(st)
navigation(st, "AI Assistant")
st.title("AI Assistant")
st.write("For general health education only. This assistant cannot diagnose, prescribe or replace medical advice.")

def suggest(question):
    st.session_state.assistant_question = question


with st.container(key="compose"):
    st.caption("Try a question")
    with st.container(horizontal=True, gap="small"):
        for question in ("How can I sleep better?", "What makes a balanced meal?", "How can I stay active at work?"):
            st.button(question, on_click=suggest, args=(question,))
    user_query = st.text_area("Your question", key="assistant_question", placeholder="What habits can help me sleep better?", max_chars=1000)
    dietary_plan = st.checkbox("Include a seven-day meal plan")
    if dietary_plan:
        with st.expander("Meal preferences · fictional adult profile", expanded=True):
            left, right = st.columns(2)
            with left:
                gender = st.selectbox("Gender", ["Male", "Female", "Other"])
                conditions = st.text_input("Medical conditions (optional)", max_chars=200)
            with right:
                age = st.number_input("Age", min_value=18, max_value=120, step=1)
                allergies = st.text_input("Allergies (optional)", max_chars=200)
    st.caption("Use fictional adult examples only. Gemini receives your question and, for meal plans, fictional profile details. Prompts may be reviewed or used for model improvement. Never enter real health or contact information.")
    send = st.button("Ask assistant", type="primary", icon=":material/send:")

if send:
    if len(user_query) > 1000 or private_input(user_query) or (
        dietary_plan and (not 18 <= age <= 120 or any(len(x) > 200 or private_input(x) for x in (conditions, allergies)))
    ):
        st.error("Use a short fictional example without contact information.")
    elif not user_query.strip():
        st.error("Please enter a query.")
    else:
        with st.spinner("Preparing your answer…"):
            # Temporary LiveTest diagnostics. Never include exception messages or response bodies.
            stage = "configuration"
            try:
                api_key = os.getenv("GEMINI_API_KEY", "")
                model = os.getenv("GEMINI_MODEL", "")
                if not api_key.strip() or not model.strip():
                    missing = "GEMINI_API_KEY" if not api_key.strip() else "GEMINI_MODEL"
                    st.error(f"Gemini diagnostic — missing configuration ({missing})")
                    st.stop()
                if not re.fullmatch(r"[a-zA-Z0-9._-]+", model):
                    st.error("Check GEMINI_MODEL.")
                    st.stop()
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

                # ---- Build Prompt for Gemini ----
                base_prompt = f"""
                You are a public health awareness assistant.
                Always provide disease awareness, prevention tips, and healthy lifestyle guidance.

                User Question: {user_query.strip()}
                """

                if dietary_plan:
                    age_group = "18-39" if age < 40 else "40-64" if age < 65 else "65+"
                    base_prompt += f"""
                    Fictional profile: {gender}, age group {age_group}
                    Conditions: {conditions.strip()}
                    Allergies: {allergies.strip()}
                    IMPORTANT: The user requested a personalized 7-day dietary plan.
                    After giving awareness and prevention tips, provide the plan in this exact format:

                    Day, Breakfast, Lunch, Dinner, Snacks
                    Day 1, ...
                    Day 2, ...
                    ...
                    Day 7, ...

                    Keep it short, simple, and personalized.
                    """

                payload = {
                    "contents": [
                        {"parts": [{"text": base_prompt}]}
                    ]
                }

                stage = "request"
                response = requests.post(
                    url, json=payload, headers={"x-goog-api-key": api_key},
                    timeout=45, allow_redirects=False,
                )

                if response.status_code == 200:
                    stage = "HTTP 200 — invalid JSON"
                    data = response.json()
                    stage = "HTTP 200 — unexpected response format"
                    if (data.get("promptFeedback") or {}).get("blockReason"):
                        st.error("Gemini diagnostic — HTTP 200 — prompt blocked")
                        st.stop()
                    answer = data["candidates"][0]["content"]["parts"][0]["text"]
                    if not isinstance(answer, str) or not answer.strip():
                        st.error("Gemini diagnostic — HTTP 200 — empty or non-text answer")
                        st.stop()
                    stage = "HTTP 200 — displaying response"

                    with st.container(key="response"):
                        with st.chat_message("user", avatar=":material/person:"):
                            st.text(user_query)
                        with st.chat_message("assistant", avatar=":material/forum:"):
                            if dietary_plan:
                                show_meal_plan(answer)
                            else:
                                st.markdown(answer)
                else:
                    st.error(f"Gemini diagnostic — HTTP {response.status_code}")


            except Exception as exc:
                if stage == "request":
                    if isinstance(exc, requests.exceptions.Timeout):
                        stage = "timeout"
                    elif isinstance(exc, requests.exceptions.ConnectionError):
                        stage = "network connection"
                st.error(f"Gemini diagnostic — {stage} ({type(exc).__name__})")
