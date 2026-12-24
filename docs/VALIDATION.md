# Validation results

The cloud review used Python 3.12.14 on Linux and Streamlit 1.69.0. An isolated install from requirements.txt succeeded. All seven direct imports loaded and uv pip check found no dependency conflicts across 67 installed packages. Version ranges allow future releases.

Run `python -m unittest -v test_offline` from the repository root. All nine checks passed. They cover registration calls, sign-in success and rejection, a missing ID token, protected pages, logout, a blank question, one parsed meal row and a synthetic facility at the Hyderabad fallback. Streamlit, Firebase, HTTP, map rendering and geocoding are mocked. These tests verify application decisions, not provider behavior.

A separate temporary copy ran under Streamlit in Chromium. With Firebase initialization and sign-in responses simulated, the login form rendered and navigation reached the dashboard and chatbot. The simulation is excluded from this repository.

Live account creation, password verification, Firestore writes, Gemini output, geocoding, facility results and interactive map rendering remain unverified. See [manual checks](SETUP.md). Use fictional data only.
