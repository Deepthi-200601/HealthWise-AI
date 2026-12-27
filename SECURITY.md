# Security and release checks

Use a dedicated test project and fictional data. Keep service-account JSON outside the checkout. Never post credentials, prompt content, account details or request logs in issues.

## Before sharing or hosting

- Confirm that any previously embedded Gemini key is disabled and review historical usage. Check repository history, backups and synchronized copies separately. Ignore rules affect future additions only.
- Review who could access the original Firebase service account. Confirm the Web API key and Admin account belong to the same project. Restrict keys to required APIs and grant the minimum IAM permissions. [Admin SDK access bypasses Firestore rules](https://firebase.google.com/docs/firestore/security/get-started). Test rules separately for unauthenticated and cross-user access.
- Registration writes a profile under the new UID. An authentication account can exist without a confirmed profile. Reconcile these records manually. Require email verification and shared abuse controls before hosting.
- Session checks run on page execution. Local logout clears the current session only. Rate limits are in memory and reset with the process.
- Review [Gemini terms](https://ai.google.dev/gemini-api/terms), [Nominatim policy](https://operations.osmfoundation.org/policies/nominatim/) and [Overpass capacity guidance](https://dev.overpass-api.de/overpass-doc/en/preface/commons.html) before changing scale or use.

## Dependency review

The Windows snapshot pins pip 26.3.1 and Pillow 13.0.0. [GHSA-rr9w-vmjp-9cg9](https://osv.dev/vulnerability/GHSA-rr9w-vmjp-9cg9) concerns integer operations in Pillow ImageMath. No patched stable release was available at review. The app uses bundled artwork and provides no image upload or ImageMath evaluation. Keep this restriction, monitor upstream and update the lock with a verified fixed wheel before deployment. Recheck advisories after any dependency change.
