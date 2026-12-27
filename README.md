# HealthWise AI

**An independent project by Deepthi Priya Battula**

HealthWise AI is a Python and Streamlit application for exploring general health questions, organizing a sample week of meals and finding nearby hospitals and pharmacies.

![HealthWise AI dashboard with assistant and care finder](screenshots/dashboard.png)

## Problem and objectives

A person looking for general wellness information may need separate tools to ask a question, organize meals and locate care. I built HealthWise AI to bring these tasks into a single signed-in workspace. My objectives were to keep the workflow simple, minimize personal information sent to external services and make incomplete results visible.

## Product walkthrough

### Sign in

Register with a name, email and password or sign in with an existing Firebase account. The dashboard links to both tools and provides logout.

![Login with the locally illustrated landscape](screenshots/login.png)

### Ask a question

Choose a suggested question or write your own. General questions are sent without the meal profile.

![AI Assistant answering a fictional workplace wellness question](screenshots/ai-assistant.png)

### Explore a meal plan

Enable the meal option for a fictional adult. The parser separates introductory text from the meal table, removes repeated headers and displays complete days in order. Partial weeks trigger a warning. Unparseable answers remain readable as text.

![Seven-day sample meal table and introduction](screenshots/dietary-plan.png)

### Find care

Search a public place within 1–10 km. Filter hospitals and pharmacies without repeating the facility search. Distances are straight-line estimates. The map identifies the search center and displays the search radius.

![HITEC City search with markers and distance-sorted results](screenshots/find-care.png)

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). The screenshot shows a public place. Listings may change.

## Architecture and workflow

| Layer | Implementation |
| --- | --- |
| Interface | Streamlit, shared styles and local artwork in `design.py`, `healthwise.css` and `assets/` |
| Identity | Firebase Authentication REST sign-in and Firebase Admin token verification in `app.py` and `security.py` |
| Profiles | Cloud Firestore stores name and email under `users/{uid}` during registration |
| Assistant | Requests calls Gemini from the server. pandas presents structured meals |
| Care search | geopy and Nominatim resolve places. Overpass finds OpenStreetMap nodes, ways and relations. Folium and streamlit-folium render the map |

The browser connects to Streamlit. The server verifies identity on protected page runs and then handles each tool independently. Chat prompts and searches are not written to Firestore by this application. If geocoding fails, the map labels its fallback to Hyderabad. A failed facility lookup is reported separately from an empty search.

## Run locally

The reproducible setup targets **64-bit Windows, Python 3.12 and PowerShell 7.1+**. Open a terminal at the project root. Review [security notes](SECURITY.md) before installing.

```powershell
py -3.12 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install --only-binary=:all: --require-hashes -r requirements-win-py312.lock
& $python -m pip check
& $python -m unittest -v test_offline
```

The lock includes pip and the complete application dependency set. The direct dependencies are listed in `requirements.txt`. Other platforms need their own compatible wheel hashes.

### Configure services

1. Create a dedicated Firebase test project. Enable Email/Password under Authentication and create the default Firestore database.
2. Register a web app and obtain its Web API key. Use a service account from the same project with the required Authentication and profile-write permissions. Store the JSON outside the project.
3. Obtain a Gemini key with access to the configured model. Check quota and terms before testing. Public map services require internet access.

[.env.example](.env.example) documents the environment variables. Streamlit reads the process environment directly. No dotenv loader is required.

```dotenv
GOOGLE_APPLICATION_CREDENTIALS=
FIREBASE_WEB_API_KEY=
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.1-flash-lite
```

Run the following in the same private PowerShell session. Paste the absolute JSON path without quotes at the first prompt. Press Ctrl+C to stop.

```powershell
try {
    $env:GOOGLE_APPLICATION_CREDENTIALS = Read-Host "External service account JSON path" -MaskInput
    $env:FIREBASE_WEB_API_KEY = Read-Host "Firebase Web API key" -MaskInput
    $env:GEMINI_API_KEY = Read-Host "Gemini API key" -MaskInput
    $env:GEMINI_MODEL = "gemini-3.1-flash-lite"
    & $python -I -m streamlit run app.py --server.address=127.0.0.1 --server.port=8501 --client.showErrorDetails=none
} finally {
    Remove-Item Env:GOOGLE_APPLICATION_CREDENTIALS, Env:FIREBASE_WEB_API_KEY, Env:GEMINI_API_KEY, Env:GEMINI_MODEL -ErrorAction SilentlyContinue
}
```

Open [HealthWise AI locally](http://127.0.0.1:8501). Use synthetic accounts and fictional adult examples only.

## Testing and privacy

The 19 offline tests use mocked external services. They cover sign-in, registration failures, protected pages, logout, token checks, attempt limits, prompt minimization, meal parsing and map fallback. The screenshots show a local browser walkthrough with a test account, live assistant responses and public map results.

- The server checks Firebase token identity, expiry and revocation. Inactivity expires a session after 30 minutes on the next page run. Sign in again after token expiry.
- Login and registration attempts are limited in memory. Logout clears local session state.
- Meal requests include an age group and fictional preferences. Gemini may retain or review prompts. Keep personal and sensitive information out of all fields.
- Nominatim receives place text, Overpass receives search coordinates and radius, and the browser loads external map tiles. Avoid private addresses.

## Scope and limitations

**For educational demonstrations only.** Generated content can be inaccurate or unsafe for individual needs. Do not rely on it for diagnosis, treatment, prescriptions, allergy safety or emergencies. Consult qualified professionals. Confirm facility details directly before traveling.

Provider availability, quotas, missing map records and inconsistent response formats can affect results. This project is intended for local evaluation. See [security notes](SECURITY.md) for unresolved dependency and deployment checks.

## Future improvements

- Add email verification, shared rate limiting and profile recovery.
- Evaluate structured meal responses with schema validation.
- Expand accessibility testing and add browser-level regression coverage.
