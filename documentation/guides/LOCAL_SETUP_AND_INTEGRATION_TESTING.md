# ScholarSpot — Local Setup, Git Workflow and Integration Acceptance

**Documentation update: 30 December 2026.** Backend contract baseline: supplied 28 December backend snapshot, identified as `29e85aa`; the owner reports `develop` now at `b08f4d7` (database fixtures and restore documentation added). The live repository was not independently fetched. Frontend integration is still in progress. The [backend audit](../testing/BACKEND_AUDIT_2026-12-28.md) reports 225 passing automated tests, 68 isolated API checks and 8 mocked collector checks; these do not prove production readiness or browser end-to-end acceptance.

**Handoff baseline:** 26 December 2026 — backend `develop` at `29e85aa`; 225/225 automated backend tests passed locally after cleanup. Last inspected `frontend` commit: `5fe88bc`. Fetch both branches and confirm any subsequent changes. These documents reflect owner-provided code and test logs; the actual remote repository, partner's browser and current CI run were not independently inspected.

## 1. Team workflow

Shared repository: https://github.com/tejashreekhade140-arch/Scholarship_Recommendation_and_Verification_System

- Backend owner: develop branch, Django REST APIs, MySQL models, permissions, tests, API contracts.
- Frontend partner: frontend branch, React pages, authentication, UI state, API connections and responsive UI.
- Main is the faculty submission branch. Do not force push, overwrite a partner's branch, or merge unfinished UI/guesswork into develop/main.
- Share integration changes via Git commits and agreed pull requests. A separate integration branch/worktree is useful for testing the combined app; coordinate before merging, review any backend file changes, resolve conflicts deliberately.
- Keep local .env, venv, node_modules, database dumps, JWTs and personal data out of Git. The untracked schema audit JSON is not a database backup and was intentionally excluded from recent commits.

Use PowerShell from the repository:

```powershell
git fetch origin
git status -sb
git log -3 --oneline origin/develop
git log -3 --oneline origin/frontend
```

The owner already pushed the confirmed changes:

| Commit | Purpose |
|---|---|
| b517c11 | Verified scholarship visibility and Student profile access |
| c97ccff | Verified access enforcement for eligibility APIs |
| 5e4428c | Visibility across saved scholarships, dashboard and reminders |
| 8894332 | Authenticated password change and JWT revocation |
| f4d5af8 | Centralized admin permission checks |
| 0ef1c5f | Admin notification monitor API |
| 29e85aa | Remove unused document, documents and verification scaffolds |

Earlier commits include reports (5f6ad4e), background reminder runner (6b30100), env template/access hardening (d2bd922) and backend CI workflow (3c9a1e2). CI result is not confirmed by the local test output.

## 2. Database setup on both laptops

The owner currently uses local MySQL on port 3306 with a dedicated integration schema, scholarspotintegration. The original development schema was separate. There is no confirmed hosted shared MySQL. On your partner's laptop 127.0.0.1 refers to her own computer. Do not open port 3306 to the public internet or share the owner's MySQL password/secret key. React communicates with Django over HTTP; it never connects directly to MySQL.

**Recommended:** use an independent local database for standalone development, or privately call the owner's Django API during agreed integration sessions. React never needs MySQL credentials. Use a dedicated local MySQL application account permitted only on the development database and the corresponding Django test database; don't use root in the running application. Create database/account in MySQL Workbench with your local administrator. Use distinct local credentials. The 11 custom model tables are created by Django migrations, plus Django/framework tables. No schema migrations were needed for the recent visibility, password-change, permission, monitoring or scaffold updates.

For a clean development environment, create and activate a Python venv if not already installed. In the backend directory:

```powershell
py -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Only copy .env.example when .env does not already exist. Do not overwrite an existing working .env. Fill your own local values (the following are placeholders, never share actual secrets):

```dotenv
SECRET_KEY=<generate-your-own-secret-key>
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
DB_NAME=scholarspot_submission
DB_USER=<your-local-dedicated-mysql-user>
DB_PASSWORD=<your-local-database-password>
DB_HOST=127.0.0.1
DB_PORT=3306
CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=
```

Generate your own Django secret locally (never paste output into Git or chat):

```powershell
.\venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
git check-ignore -v .env
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

If tests cannot create test_scholarspot_submission, check local grants with the database administrator; do not point tests at the existing real database. Avoid real SMTP in synthetic demo environments. Console mail is visible to the developer only and is not inbox delivery.

## 3. Reproducible scholarship dataset

Commit `b08f4d7` (reported by the owner on 30 December) added four files to [database/demo_data](../../database/demo_data/): the UTF-8 scholarship fixture, verification metadata, restoration helper and [database setup guide](../../database/demo_data/DATABASE_SETUP.md).

- A clean restore to the separate schema `scholarspot_restorecheck` was reported successful for 16 scholarship records, 80 criteria and 79 document requirements.
- The exported verification metadata has 16 historical decisions (2 Verified, 14 Pending). These are historical status records, not evidence that all application windows or rules remain current. Follow the restore guide's safe Pending-first verification workflow; review each official source before publishing.
- The fixture is for the scholarship dataset only, not live student records, administrator credentials, OTPs or JWTs. Create local test accounts separately.
- Do not load fixtures into a non-empty live integration database: primary-key collisions can replace existing records. Use a fresh, separate database following the guardrails in the setup guide. Verify the database name before importing.
- Keep the raw MySQL backup and schema audit private. Keep scholarship dates truthful: expired scholarships must remain hidden; never extend dates solely to populate a dashboard. Review official current deadlines and eligibility before the final demonstration.

## 4. Start backend and frontend

Terminal A, from backend folder:

```powershell
.\venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Terminal B, from frontend folder:

```powershell
npm ci
npm run dev
```

If no npm lockfile, use npm install according to the existing frontend workflow. Local frontend .env.local:

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Restart Vite after editing env. Origin only (no /api suffix). For remote collaboration, the backend owner runs Django bound to loopback and uses the privately shared Tailscale Serve HTTPS proxy after verifying that no public Funnel is configured. The partner retains her local Vite server and changes only the frontend .env.local to the private HTTPS origin. Keep the owner's Django, MySQL and private proxy running during agreed tests. Do not publish the development backend through Funnel, expose MySQL, share database or admin passwords in Git, or change code/server branches while the partner is actively testing. Check the configured ALLOWED_HOSTS and exact Vite CORS origin; no wildcard CORS workaround. Verify the API root and inspect Network responses. Close the private testing connection when the session is finished. Check the real Vite port against CORS allowed origins. Keep backend running concurrently in another terminal. A test command does not start the development server. Django runserver is for local development, not production or public exposure. For final hosted demonstration use a properly configured shared Django service and private database, not personal laptop MySQL exposure.

Common errors:
- Connection refused/unable to connect: start Django and check host/port.
- 401: missing/expired/invalid bearer, account inactive, or password changed. Log in afresh or perform a controlled refresh.
- 403: wrong role or missing staff privilege for admin.
- 404: unknown path/ID, missing profile, or unavailable scholarship. Do not hardcode IDs.
- 400: serializer validation; show field-level errors.
- CORS blocked: verify frontend origin, API host and CORS config; do not allow every origin to bypass this.
- GET /api/... typed into PowerShell: HTTP documentation, not an executable command. Use Invoke-RestMethod or a REST client.

## 5. Safe local HTTP smoke test

With Django running, get fresh admin credentials locally without printing tokens. Never share the password or raw JWTs.

```powershell
$email = Read-Host "Enter local admin email"
$securePassword = Read-Host "Enter local admin password" -AsSecureString
$credential = [System.Net.NetworkCredential]::new("", $securePassword)
try {
    $login = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/auth/login/" -Method Post -ContentType "application/json" -Body (@{email=$email;password=$credential.Password} | ConvertTo-Json) -ErrorAction Stop
} finally {
    Remove-Variable credential,securePassword -ErrorAction SilentlyContinue
}
$login.user.role
$headers = @{Authorization="Bearer $($login.tokens.access)"}
$notifications = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/admin/notifications/" -Method Get -Headers $headers
$notifications.stats
$notifications.schedule
```

Use authorized local admin only. If role isn't Admin, stop and use the correct account. Share sanitized stats and error messages, not personal student records or token bodies. Inspect actual response fields in DevTools/Network or controlled HTTP tests.

## 6. Automated and integration tests

Backend owner verification: after 29e85aa, all 225 tests passed; Django system check identified no issues and no model changes detected. The line "Email delivery failed for reminder ..." during the suite is intentional in a failed-delivery regression test if the suite finishes OK. It does not prove actual SMTP delivery. Run:

```powershell
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\venv\Scripts\python.exe manage.py test -v 1
```

Targeted suites (baseline):

```powershell
.\venv\Scripts\python.exe manage.py test eligibility -v 2
.\venv\Scripts\python.exe manage.py test reminders.test_reminders -v 2
.\venv\Scripts\python.exe manage.py test accounts.test_change_password -v 2
.\venv\Scripts\python.exe manage.py test accounts.test_admin_permissions -v 2
.\venv\Scripts\python.exe manage.py test reminders.test_admin_notifications -v 2
```

Frontend run existing lint/test scripts if defined, then `npm run build`. Check case-sensitive imports such as Register.jsx (an older App.jsx imported lowercase register), router guards, loading/error/empty states, and protected report downloads. Confirm build output and test each page against real HTTP requests (not hardcoded arrays). Review the GitHub Actions workflow and actual latest run result in GitHub.

### Joint acceptance matrix (not passed until both partners execute)

| Flow | Expected result |
|---|---|
| Register and login | Student created, tokens returned, role-correct redirect |
| Admin login | Real staff Admin credentials required; no demo bypass |
| JWT refresh/logout | Rotate both token values as required; invalid refresh falls back to login |
| Profile | Own GET/POST/PUT; missing-profile guidance; correct dashboard |
| Scholarship discovery | Only active verified and not-expired scholarship for students/public; admin can read all |
| Eligibility | Read real status/reasons; hidden scholarship 404; POST analysis then GET saved record |
| Recommendations | Dynamic eligible/needs-review sections, no fake probability; empty lists valid |
| Save/unsave | Use real scholarship ID; persisted bookmark and reminder creation; unavailable bookmark removable |
| Student reminder/dashboard | 7/2 day schedule; unavailable and cancelled exclusion |
| Forgot password | Correct verify-otp route; 6 digit string; email backend behavior understood |
| Change password | Correct old password required, old JWTs revoked, login with new password |
| Admin student management | Search/filter and activate/deactivate only student account |
| Admin scholarship verification | CRUD criteria/doc metadata, verification history; unverified hidden from public |
| Admin import review | Pending list, PATCH, approve/reject; separate verification for visibility |
| Reports | Six report types; real authenticated JSON and CSV/PDF downloads |
| Admin notifications | Real stats, search/status/pagination; read-only schedule; no emails sent by GET |
| Security | 401/403; staff student and non-staff admin denied; student data isolated |
| Release | Backend tests + React build + actual browser end-to-end checks + CI + review |

## 7. Reminder scheduling and final deployment

Emails are processed by the existing Django management command, not by the dashboard request. To inspect without sending:

```powershell
.\venv\Scripts\python.exe manage.py send_deadline_reminders --dry-run
```

The background runner exists but the owner previously stopped the Windows scheduled task because automatic console windows disrupted an examination. Do not assume the scheduler runs or enable it on the partner's laptop automatically. Use development dry-runs and controlled test email delivery outside exams. Before an online deployed demo, arrange an approved server-side schedule and logging, rather than relying on either student's laptop. Pending records and a successful monitoring GET do not prove delivery; Sent means the email backend accepted the message, not that it reached the inbox.

No direct frontend MySQL calls, no secrets in Git, no unsupported reminder settings or application tracking. The reminder task was disabled during examinations; re-enable it only after deliberate testing and coordination. Final project completion depends on joint testing and review before merge into main.
