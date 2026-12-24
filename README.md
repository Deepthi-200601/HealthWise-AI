# HealthWise AI

A Streamlit prototype for exploring health questions and finding nearby hospitals and pharmacies. It combines Gemini responses with a location search built on OpenStreetMap data.

**Original developer** · [Deepthi Priya Battula](https://github.com/Deepthi-200601)

## Project ownership

Deepthi Priya Battula independently built the original application, including the Streamlit dashboard, Firebase account and profile workflows, Gemini chatbot, meal planner and OpenStreetMap facility search.

The [portfolio revisions](docs/ARCHITECTURE.md) include authentication fixes and safer credential handling. The [validation report](docs/VALIDATION.md) covers the later tests and browser checks.

## Problem and approach

Someone researching prevention may also want to know which facilities are nearby. HealthWise AI puts both tasks behind a shared dashboard. Users can ask a question with personal context or search a map independently. The app does not use the question to recommend a facility.

## What the app does

1. **Register and sign in.** Firebase Authentication creates the account. Firestore stores the name and email under the Firebase user ID. Sign-in checks email and password.
2. **Choose a tool.** The dashboard offers two shortcuts, sample health notices and logout.
3. **Ask a question.** The chatbot sends the question, age, gender, conditions and allergies to Gemini. An optional prompt requests seven days of meals. Recognized comma-separated rows appear in a pandas table.
4. **Explore a location.** Enter a city or address and choose a radius from 1 to 10 km. The map marks hospitals in red and pharmacies in green. A table lists facility names, types and geodesic distances. Unsuccessful geocoding defaults to Hyderabad.

## Interface preview

Captured in Chromium with simulated Firebase sign-in. The dashboard shows sample notices.

| [Login](screenshots/login.png) | [Dashboard](screenshots/dashboard.png) | [Chatbot](screenshots/chatbot.png) |
| --- | --- | --- |
| ![Sign-in form](screenshots/login.png) | ![Dashboard shortcuts](screenshots/dashboard.png) | ![Question form](screenshots/chatbot.png) |

[Validation results](docs/VALIDATION.md) · Nine offline tests passed. Live service checks remain open.

## Architecture

```mermaid
flowchart TD
    B[Browser] --> S[Streamlit app]
    S --> A[Firebase Authentication]
    S -->|Name and email on registration| F[Cloud Firestore]
    S --> D[Dashboard]
    D --> C[Chatbot]
    C -->|Prompt via Requests| G[Gemini API]
    C --> P[pandas table or text]
    D --> M[Map search]
    M -->|Place query via geopy| N[Nominatim]
    M -->|Coordinates and radius| O[Overpass API]
    M --> V[Folium map and distance table]
```

Python and Streamlit handle navigation and session state. Firebase Admin handles registration and profile writes. Requests handles password sign-in, generation and facility lookup. geopy calculates distances and streamlit-folium embeds the interactive map.

## Repository

```text
app.py                    Registration, sign-in and routing
pages/
  dashboard.py            Shortcuts, sample notices and logout
  chatbot_page.py         Gemini prompt and meal table
  map_page.py             Geocoding, search and map display
docs/
  ARCHITECTURE.md         Request flow and implementation changes
  SETUP.md                Configuration and local checks
  SECURITY.md             Privacy review and deployment risks
screenshots/              Browser captures with simulated sign-in
.env.example              Placeholder settings
.gitignore                Local file exclusions
requirements.txt          Direct Python dependencies
test_offline.py           Mocked workflow tests
```

## Run locally

From the repository root in PowerShell with Python 3.12 installed, create an isolated environment.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Follow the [setup guide](docs/SETUP.md) to set `GOOGLE_APPLICATION_CREDENTIALS`, `FIREBASE_WEB_API_KEY`, `GEMINI_API_KEY` and `GEMINI_MODEL`. The example file is a reference and is never loaded automatically.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Run the offline checks with `.\.venv\Scripts\python.exe -m unittest test_offline` from the same folder.

## Privacy and limits

Use synthetic examples only. The app sends health context and location data to external providers. Read the [security review](docs/SECURITY.md) before configuring services. This prototype has no demonstrated clinical validation. Do not use it for diagnosis, treatment, emergency decisions or allergy-safe meal planning.

- Dashboard notices are fixed examples. There is no live alert feed.
- Gemini output can be inaccurate. The parser may include a header, miss meals or hide the introductory explanation when a table is shown.
- Only mapped hospital and pharmacy nodes are queried. Distances are straight-line estimates. Results are unsorted and do not confirm opening hours or availability.
- There is no saved chat history, appointment booking or routing.

## Possible next steps

Validate structured meal responses, retain the accompanying explanation, add explicit consent and session expiry, and support facility areas and distance sorting. See the [architecture notes](docs/ARCHITECTURE.md) for current behavior.
