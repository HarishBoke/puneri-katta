# Puneri Katta – TG Check-in

Private, invite-only monthly check-ins for the Puneri Katta trust group.
Live at **https://puneri-katta.web.app** (Firebase, free Spark plan).

## How changes go live
1. A change is pushed to `main` (or opened as a pull request).
2. GitHub Actions builds the app and runs every test: the Firebase end-to-end test
   (sign-in, invite list, import, roles, security rules) plus all app suites.
3. Only if everything passes, and only from `main`, it deploys the app and the
   Firestore security rules to the `puneri-katta` Firebase project.

Deploy access is keyless (Google Workload Identity): only this repository's `main`
branch can deploy, and no secret keys are stored anywhere.

If something ever looks wrong: Firebase console → Hosting → Release history → Roll back.

## Layout
- `app/index.html` – the app (single page).
- `build/` – turns the app into the Firebase build (`make_fb.py`), the Firebase layer
  (`src/fb.js`) and test fakes that mirror the security rules.
- `firestore.rules` – who can read and write what, enforced by Google.
- `tests/` – end-to-end and app test suites. Tests create their own fake group;
  no real member data or passphrase is ever stored in this repository.

## Local
    npm install && pip install playwright pillow && python -m playwright install chromium
    npm run build && npm test
