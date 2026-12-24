# Security and privacy review

This is a source review. No cloud project settings, user records or credential contents were inspected.

## Before sharing

Rotate the previously embedded Gemini key and review its usage. Check who could access the original Firebase credential, including through sync or backups. Replace it if exposure is possible. Keep the original project private. Publish only reviewed files from this copy. Ignore rules cannot remove secrets from existing history.

## Access control

The original login looked up an email without checking the password. The copy uses [Firebase password sign-in](https://firebase.google.com/docs/reference/rest/auth#section-sign-in-email-password). All three pages check a server-side session flag. Logout clears local state. There is no token refresh, revocation check, explicit session timeout, email verification requirement or app-level rate limit. Add these controls before hosting.

The Admin client writes profiles with server privileges. [Firestore server clients bypass database rules](https://firebase.google.com/docs/firestore/security/get-started). Restrict IAM privileges, deny unnecessary client access and verify project alignment between the service account and Web API key. Never let a user select another profile's document ID. Account creation and profile writes are separate operations without rollback.

## Data leaving the app

- Firebase handles account details and passwords. Firestore stores name and email. Redact request URLs in logs because sign-in uses a Web API key parameter.
- Gemini receives the question and demographic and health fields. The prompt does not enforce medical safety. Treat generated Markdown as untrusted and restrict external content before deployment.
- Nominatim receives location text. Overpass receives coordinates and radius. Map tiles and browser assets can reveal network and map-view information. Failed geocoding still triggers a search centered on Hyderabad. The marker can be misleading.
- The app has no consent workflow, retention or deletion controls, or verified provider retention settings. Avoid real personal data, especially children's information. Review provider terms, quotas, caching and [Nominatim usage requirements](https://operations.osmfoundation.org/policies/nominatim/) before hosting. Configure an identifiable user agent and throttling.

Use synthetic data in demos. Inspect screenshots for identifiers and location details before deliberately including them. Report issues privately with redacted reproduction steps.
