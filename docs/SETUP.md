# Local setup

Use a dedicated development project and fictional inputs. Install the dependencies using the [README](../README.md). Run all commands from the folder containing app.py.

1. Enable email/password sign-in in Firebase Authentication and create a Firestore database in the same project. Registration creates a users document on first successful write.
2. Supply a restricted server identity with permissions for account creation and profile writes. Keep the service account JSON outside the repository and outside synced folders. Protect the file with OS access controls.
3. Obtain the matching project's Firebase Web API key for [password sign-in](https://firebase.google.com/docs/reference/rest/auth#section-sign-in-email-password). Use a separate [Gemini key](https://ai.google.dev/gemini-api/docs/api-key) and select an available model supporting generateContent. Supply only the model ID without the models/ prefix.
4. Inject the following values into the Streamlit process using a local secret manager. The PowerShell example uses placeholders. Avoid pasting secrets into shell history.

```powershell
$env:GOOGLE_APPLICATION_CREDENTIALS = 'C:\outside-repo\service-account.json'
$env:FIREBASE_WEB_API_KEY = 'REPLACE_WITH_FIREBASE_WEB_KEY'
$env:GEMINI_API_KEY = 'REPLACE_WITH_GEMINI_KEY'
$env:GEMINI_MODEL = 'REPLACE_WITH_MODEL_ID'
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Firebase settings are needed at startup. Gemini settings are read only on submission. Restart the server after configuration changes. Never share logs containing request URLs.

## Checks for a configured development environment

- In a new session, protected pages should stop before rendering tools.
- Register a fictional account, test a wrong password, then sign in with the correct one. Registration can partially succeed if the database write fails.
- A blank chatbot question should stop before generation. Check text and meal output separately.
- Search a public city and confirm the displayed center before interpreting results. Map requests need access to Nominatim, Overpass and map assets.
- Log out and check that the previous map is gone.

These steps describe manual verification. External calls can incur charges and send data to providers.
