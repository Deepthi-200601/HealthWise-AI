import os
import re
import streamlit as st
import requests
import pandas as pd

# ---- Check Login State ----
if 'logged_in' not in st.session_state or not st.session_state.logged_in:
    st.warning("⚠️ Please login first from the Home page!")
    st.stop()

st.title("🤖 AI Health Chatbot (Awareness Only)")

st.write("💡 This chatbot gives **disease awareness, prevention tips, and lifestyle guidance**. It does **not** provide medical prescriptions.")

# ---- Collect User Info Every Time ----
gender = st.selectbox("Gender", ["Male", "Female", "Other"])
age = st.number_input("Age", min_value=1, max_value=120, step=1)
conditions = st.text_input("Medical Conditions (if any)")
allergies = st.text_input("Allergies (if any)")
dietary_plan = st.checkbox("Include a dietary plan in response?")

# ---- User Query ----
user_query = st.text_area("Enter your health query (e.g., 'How can I prevent diabetes?')")

if st.button("Ask Chatbot"):
    if not user_query.strip():
        st.error("❌ Please enter a query.")
    else:
        with st.spinner("🤔 Thinking..."):
            try:
                api_key = os.environ["GEMINI_API_KEY"]
                model = os.environ["GEMINI_MODEL"]
                if not re.fullmatch(r"[a-zA-Z0-9._-]+", model):
                    st.error("Check GEMINI_MODEL.")
                    st.stop()
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

                # ---- Build Prompt for Gemini ----
                base_prompt = f"""
                You are a public health awareness assistant.
                Always provide disease awareness, prevention tips, and healthy lifestyle guidance.

                User Info:
                - Gender: {gender}
                - Age: {age}
                - Medical Conditions: {conditions}
                - Allergies: {allergies}

                User Question: {user_query}
                """

                if dietary_plan:
                    base_prompt += """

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

                response = requests.post(
                    url, json=payload, headers={"x-goog-api-key": api_key},
                    timeout=45, allow_redirects=False,
                )

                if response.status_code == 200:
                    data = response.json()
                    answer = data["candidates"][0]["content"]["parts"][0]["text"]

                    if dietary_plan and "Day 1" in answer:
                        # Try to parse into a table
                        rows = []
                        for line in answer.splitlines():
                            if line.startswith("Day"):
                                parts = [p.strip() for p in line.split(",")]
                                if len(parts) == 5:
                                    rows.append(parts)

                        if rows:
                            st.success("💡 Awareness & Prevention Tips (Summary above)")
                            st.markdown("### 🥗 Personalized 7-Day Dietary Plan")
                            df = pd.DataFrame(rows, columns=["Day", "Breakfast", "Lunch", "Dinner", "Snacks"])
                            st.table(df)
                        else:
                            st.success("💡 Chatbot Response:")
                            st.markdown(answer)
                    else:
                        st.success("💡 Chatbot Response:")
                        st.markdown(answer)
                else:
                    st.error(f"⚠️ API Error: {response.status_code}")


            except Exception:
                st.error("Request failed. Check your inputs and service configuration.")
