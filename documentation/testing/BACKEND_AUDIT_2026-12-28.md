# ScholarSpot backend audit — 28 December 2026

## Executive result

**PASS for the audited development backend.** All 225 existing automated tests passed, plus 68 independent API/behavior checks and 8 collector checks. The regular Django system check was clean. This is not a production security certification or a frontend integration result.

## Scope and isolated environment

- Input: `Scholarship_Recommendation_System.zip`. The archive's Git HEAD identifies branch `develop`, commit `29e85aa04b5b34176c9ea0e8006335981f852415`. Tests were performed on the extracted working-tree source, not an independently fetched commit.
- Django 5.2.20, DRF 3.18.3, SimpleJWT 5.5.1; Python 3.12.16 in the available Linux environment. Pure-Python dependencies were recovered from the uploaded virtual environment. Windows native binaries were not used.
- Used a separate temporary SQLite database because a MySQL server and compatible native driver were unavailable. A temporary settings module changed only the database and testing environment values, with an isolated secret and non-delivering in-memory email backend. This does not verify MySQL-specific locking or production configuration.
- The archive was read only. No source edits, GitHub pushes, real student records, actual email delivery, live NSP HTTP requests or Windows scheduled-task changes were made. The real `.env`, bundled `db.sqlite3`, Git internals, `node_modules` and Windows executables were not used for execution.

## Automated test results

| Module | Tests | Result |
|---|---:|---|
| Accounts, authentication, dashboards, admin, reports | 78 | PASS |
| Scholarships, verification, criteria and documents | 42 | PASS |
| Eligibility | 27 | PASS |
| Recommendations | 11 | PASS |
| Reminders and admin notifications | 46 | PASS |
| Scholarship import and review | 21 | PASS |
| **Total** | **225** | **PASS** |

```
Ran 225 tests in 64.016s
OK
```

No failed or errored tests. The email delivery failure log was expected in a mocked failure test, not a failure of the suite.

| Check | Result |
|---|---|
| Django system check | No issues (0 silenced) |
| makemigrations --check --dry-run | No changes detected |
| Fresh isolated database migrations | All applied |
| Reminder runner --dry-run | Exit code 0, file log produced, no emails sent |
| Deployment check | Four HTTPS-related warnings; see below |

## Independent API behavior checks

68 additional assertions passed against Django's test client using real issued JWTs, synthetic administrator/student accounts, an isolated database, and in-memory email. This checks the Django request pipeline without a live browser or actual network connection.

PASS 01: API root (HTTP 200)
PASS 02: Register student (HTTP 201)
PASS 03: Public registration cannot assign Admin
PASS 04: Duplicate email rejected (HTTP 400)
PASS 05: Invalid login rejected (HTTP 400)
PASS 06: Student login (HTTP 200)
PASS 07: JWT current user (HTTP 200)
PASS 08: Anonymous blocked from admin (HTTP 401)
PASS 09: Student blocked from admin (HTTP 403)
PASS 10: Missing profile handled (HTTP 404)
PASS 11: Create student profile (HTTP 201)
PASS 12: Read profile (HTTP 200)
PASS 13: Admin login (HTTP 200)
PASS 14: Admin role on login
PASS 15: Admin dashboard (HTTP 200)
PASS 16: Admin student list (HTTP 200)
PASS 17: Admin cannot access student-only profile (HTTP 403)
PASS 18: Admin creates scholarship (HTTP 201)
PASS 19: Hidden until verified (HTTP 404)
PASS 20: Admin verifies scholarship (HTTP 201)
PASS 21: Admin adds criteria (HTTP 201)
PASS 22: Admin adds required document (HTTP 201)
PASS 23: Student scholarship list (HTTP 200)
PASS 24: Verified scholarship detail (HTTP 200)
PASS 25: Student reads required documents (HTTP 200)
PASS 26: Student reads criteria (HTTP 200)
PASS 27: Eligibility computation (HTTP 200)
PASS 28: Eligible result for matching profile
PASS 29: Save analysis (HTTP 200)
PASS 30: Retrieve analysis (HTTP 200)
PASS 31: One additional criteria check saved
PASS 32: Generate recommendations (HTTP 200)
PASS 33: Matching scholarship returned
PASS 34: Persist recommendations (HTTP 200)
PASS 35: Save scholarship (HTTP 200)
PASS 36: Repeat save idempotent (HTTP 200)
PASS 37: Read reminders (HTTP 200)
PASS 38: Exactly two reminders scheduled
PASS 39: Read saved scholarship (HTTP 200)
PASS 40: Student dashboard (HTTP 200)
PASS 41: Admin notifications (HTTP 200)
PASS 42: Admin report catalog (HTTP 200)
PASS 43: Admin report JSON (HTTP 200)
PASS 44: Admin report csv (HTTP 200)
PASS 45: CSV Content-Type
PASS 46: Admin report pdf (HTTP 200)
PASS 47: Valid PDF signature
PASS 48: Admin imported scholarships (HTTP 200)
PASS 49: Approve synthetic import (HTTP 200)
PASS 50: Due reminder goes to in-memory email only
PASS 51: Repeat execution does not send duplicate reminder
PASS 52: Unsave scholarship (HTTP 200)
PASS 53: Forgot password request (HTTP 200)
PASS 54: Password OTP generated in memory
PASS 55: Verify generated OTP (HTTP 200)
PASS 56: Reset password (HTTP 200)
PASS 57: Reset token reuse rejected (HTTP 400)
PASS 58: Old access token revoked after reset (HTTP 401)
PASS 59: Old password rejected (HTTP 400)
PASS 60: Login after password reset (HTTP 200)
PASS 61: Authenticated change password (HTTP 200)
PASS 62: Old access token revoked after change (HTTP 401)
PASS 63: Login after password change (HTTP 200)
PASS 64: Refresh token rotation (HTTP 200)
PASS 65: Old refresh token rejected (HTTP 401)
PASS 66: Logout (HTTP 200)
PASS 67: Logout refresh token invalidated (HTTP 401)
PASS 68: CORS preflight for React localhost
ALL 68 SMOKE CHECKS PASSED

## Collector checks

The NSP collector was checked using mocked HTTP and synthetic HTML. No external scholarship website requests were performed.

PASS: Collector fetch/parse with mocked HTTP
PASS: Correct scholarship and provider extraction
PASS: Student deadline extracted instead of institute deadline
PASS: Duplicate and invalid document links ignored
PASS: Specifications and FAQ recognized
PASS: Invalid date returns None
PASS: Collector creates pending record only
PASS: Duplicate import skipped
ALL 8 COLLECTOR CHECKS PASSED (mocked HTTP)

## Findings and recommendations

1. **Sensitive archive contents:** the uploaded ZIP contains `backend/.env`, `backend/db.sqlite3`, the `.git` directory, a Windows `venv` and frontend `node_modules`. Do not distribute this archive as a source handoff. Use the GitHub tracked files with `.env.example` and synthetic fixtures. If real credentials were shared with unintended recipients or published, rotate affected credentials. The audit did not display or use the real `.env` values.
2. **Deployment settings:** `check --deploy` reports `security.W004` (HSTS), `security.W008` (SSL redirect), `security.W012` (secure session cookie) and `security.W016` (secure CSRF cookie). These are HTTPS deployment concerns rather than failures in the local HTTP development flow. Configure appropriate HTTPS and proxy-aware settings before production and verify them in that environment; do not blindly enforce HTTPS on local HTTP development.
3. **CI branch coverage:** the included workflow uses MySQL 8.4 and runs on pushes to `main` or `develop`, on pull requests targeting those branches, and by manual dispatch. A push only to `testing/integration` is not configured to trigger it automatically. Run MySQL CI manually or through a reviewed pull request before final merging; the current audit did not execute GitHub Actions.
4. **Verification still pending:** MySQL-specific checks on the integration branch, real inbox email delivery, Windows scheduled execution/no-popup behavior, live NSP collection, and complete React frontend end-to-end testing. Existing tests do not prove every possible production or concurrent scenario.

## Recommended next action

No core backend functionality failed in this audit. Keep `develop` stable, fetch the partner's latest `frontend` changes and create an isolated `testing/integration` branch. Run the combined project using a safe local test database, repeat the complete MySQL-backed test suite, run the React build and walk through actual student/admin browser flows. Fix only demonstrated issues. Protect secrets and test data. Merge to `main` only after joint integration verification.
