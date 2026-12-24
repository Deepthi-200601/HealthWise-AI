# Application architecture

Streamlit reruns the active script on interaction. The entry point configures the Firebase Admin client as a cached resource. The client is shared across sessions. User-specific state stays in Streamlit session state.

| Entry point | Data flow |
| --- | --- |
| app.py | Checks password confirmation, creates an Auth user and writes name and email to users/{uid}. Login calls Firebase password sign-in and sets logged_in and user_email on success. |
| pages/dashboard.py | Routes with st.switch_page, shows hardcoded notices and clears session state on logout. |
| pages/chatbot_page.py | Builds one prompt per submission and reads the first text part of the first candidate. If a meal plan was requested and Day 1 appears, lines starting with Day with five comma-separated fields become table rows. Otherwise the answer appears as Markdown. |
| pages/map_page.py | Geocodes the input, queries nearby hospital and pharmacy nodes and calculates distances from the center. Caches map_obj and places_list in the session for reruns. |

There is no local dataset, model training pipeline or separate application server. The source contains no Firestore reads of saved profiles and no writes of questions or locations.

## Changes in the portfolio copy

- Replaced the email lookup with password verification. A successful response must include an ID token. The token is discarded after login. Added a login guard to the map and cleared the whole session on logout.
- Replaced a relative credential file and private Firebase registry access with an external file path and public SDK methods. Missing Firebase configuration stops startup with a generic message.
- Removed the embedded Gemini key and URL key parameter. The request uses a header and a configurable model ID. The original target was gemini-2.0-flash. Model availability was not verified.
- Added timeouts and disabled redirects for credential-bearing POST requests. Hid raw service errors, switched Overpass to HTTPS and escaped facility names in tooltips.
- Retained the existing page layouts, prompts, search radius, meal parser and fallback behavior.
