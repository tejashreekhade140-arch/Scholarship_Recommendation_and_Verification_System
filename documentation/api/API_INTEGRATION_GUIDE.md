# ScholarSpot — Frontend–Backend API Integration Guide

**Documentation update: 30 December 2026.** Backend contract baseline: supplied 28 December backend snapshot, identified as `29e85aa`; the owner reports `develop` now at `b08f4d7` (database fixtures and restore documentation added). The live repository was not independently fetched. Frontend integration is still in progress. The [backend audit](../testing/BACKEND_AUDIT_2026-12-28.md) reports 225 passing automated tests, 68 isolated API checks and 8 mocked collector checks; these do not prove production readiness or browser end-to-end acceptance.

**Development branch:** `develop`
**Frontend branch:** `frontend`
**Handoff baseline:** 26 December 2026 — `develop` commit `29e85aa` (cleanup); 225/225 local backend tests passed after cleanup. Frontend commit last inspected: `5fe88bc`; fetch current branches before integration.

This guide supersedes the 22 December guide. It is based on the supplied code, the earlier API contracts and local test outputs; it is not an independent live inspection of the GitHub repository. Use the accompanying module guides, and confirm any differences against the latest local serializers and URL configuration. The reproducible scholarship fixture and metadata are now supplied separately in `database/demo_data/`; see the database setup guide.

## 1. Start the application locally

Backend (PowerShell, from project root):

```powershell
cd backend
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py runserver
```

Frontend (a separate terminal, from project root):

```powershell
cd frontend
npm ci
npm run dev
```

For independent local development, use separate MySQL databases. During the current remote integration session, the React partner calls the owner's Django API via the intended privately shared Tailscale Serve HTTPS address; only the owner runs MySQL. Start with `.env.example`, set your own database credentials and secret in the ignored `.env`, then run migrations. See the Local Setup and Integration Testing guide for database and safe demo-data workflow. Do not put database passwords, Django SECRET_KEY, email credentials, JWTs or real OTPs into Git or frontend code.

Create a local frontend environment file named `.env.local`:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Restart Vite after changing the environment file. The variable contains the server origin only; it does not end in /api.

The supplied settings already allow these development frontend origins:

- http://localhost:5173
- http://127.0.0.1:5173

The frontend and backend must be reachable from the browser. If your partner runs the frontend on another computer, localhost refers to that computer, not yours. For remote testing, set this variable to the private HTTPS origin supplied by the backend owner (without /api). Both devices must have approved access to the private connection; verify the API root before starting React. Never use a public Funnel for the development backend. For local testing use the localhost origin above. Do not expose Django's development server publicly. Do not enable all CORS origins to work around connection problems.

## 2. Shared frontend API helper

Put the selected implementation into the frontend team's existing API layer rather than duplicating request logic in every page.

```js
const BASE_URL = import.meta.env.VITE_API_BASE_URL;

export async function apiRequest(
  path,
  { method = "GET", body, accessToken } = {}
) {
  const headers = { Accept: "application/json" };

  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
  }

  if (accessToken) {
    headers.Authorization = `Bearer ${accessToken}`;
  }

  const response = await fetch(`${BASE_URL}${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body)
  });

  const data = response.status === 204
    ? null
    : await response.json().catch(() => null);

  if (!response.ok) {
    const error = new Error(
      data?.detail || data?.error || data?.message || `HTTP ${response.status}`
    );
    error.status = response.status;
    error.data = data;
    throw error;
  }

  return data;
}
```

- Keep trailing slashes exactly as shown in the route tables.
- For protected endpoints, supply the current access token. Never send the refresh token in the Authorization header.
- Read the returned role to choose the student or admin dashboard. Backend permissions remain the actual access control.
- Handle 401 by renewing the access token when appropriate or asking the user to log in again; do not continually retry a failing request. Handle 403 as insufficient permission.
- Use the API's returned validation fields for form errors. Do not assume every error is a single string.
- Do not log passwords, access tokens, refresh tokens, reset tokens or OTPs.

## 3. Authentication and account screens

| Method | Endpoint | Purpose / body |
|---|---|---|
| POST | /api/auth/register/ | name, email, password, confirm_password |
| POST | /api/auth/login/ | email, password |
| POST | /api/auth/logout/ | refresh; access token required |
| POST | /api/auth/token/refresh/ | refresh |
| GET | /api/auth/me/ | Current authenticated account |
| GET | /api/auth/student-profile/ | Read own student profile |
| POST | /api/auth/student-profile/ | Create own student profile |
| PUT | /api/auth/student-profile/ | Replace/update own profile |
| POST | /api/auth/forgot-password/ | email |
| POST | /api/auth/verify-otp/ | email, otp |
| POST | /api/auth/reset-password/ | email, reset_token, new_password, confirm_password |
| POST | /api/auth/change-password/ | current_password, new_password, confirm_password; access token required (Student or Admin) |

Example login request:

```json
{"email":"student@example.com","password":"<user-entered password>"}
```

Successful login and registration return a message, user and nested tokens. The role values used in this project are `Student` and `Admin`.

```js
const session = await apiRequest("/api/auth/login/", {
  method: "POST",
  body: { email, password }
});

const accessToken = session.tokens.access;
const refreshToken = session.tokens.refresh;
const role = session.user.role;
```

Use the user object's has_profile flag to guide a new student to the profile page. Registration creates student accounts, not admin accounts.

Refresh request: `{"refresh":"<current refresh token>"}`. Read `access` and the rotated `refresh` returned by the configured endpoint; replace both tokens atomically. The backend sets rotation, blacklist after rotation and password-based token revocation. Access lifetime: 2 hours; refresh lifetime: 7 days. After a successful password change or password reset clear tokens/reset state and reauthenticate. Old access tokens now fail authentication after password change and outstanding refresh tokens are blacklisted. Legacy tokens issued before the revocation setting may require a fresh login.

### Forgot-password flow

1. POST email to /api/auth/forgot-password/.
2. Ask the user for the six-digit OTP sent to the registered email. Keep it as a string to preserve leading zeros.
3. POST email and otp to /api/auth/verify-otp/. On success the backend returns reset_token.
4. POST email, reset_token, new_password and confirm_password to /api/auth/reset-password/.
5. Return to login after a successful reset.

**Important frontend correction:** The route is /api/auth/verify-otp/, not /api/auth/verify-reset-otp/. An earlier inspection of the partner's branch showed the incorrect second route. Check the latest code and fix it if still present.

The backend currently uses a five-minute OTP lifetime, ten-minute reset token lifetime and a 60-second resend cooldown, with additional server-side limits. The initial forgot-password response does not confirm that an address exists or that an email arrived.

### Authenticated change-password flow

Send a JSON body with `current_password`, `new_password`, `confirm_password` to `POST /api/auth/change-password/` using the access token. Success (200): `{"message":"Password changed successfully. Please log in again."}`. Wrong current password, same password, weak new password or mismatch: 400 with field errors. Invalidate local session, clear all password fields, redirect to login. Both roles are supported. See the updated Password Reset and Change API guide.

## 4. Student profile

Example create/update body (sample data only):

```json
{
  "dob": "2003-01-01",
  "course": "MCA",
  "specialization": "Computer Applications",
  "category": "SC",
  "family_income": 200000,
  "domicile_state": "Maharashtra",
  "academic_score": 70
}
```

GET returns student_id, user and the profile fields above. POST/PUT return a message and profile. Only an active authenticated Student may read/create/update their own profile. Handle a missing profile (404) with a create-profile screen; do not treat this as account deletion. Fetch GET /api/auth/me/ separately for name, email, role and has_profile. The profile GET response has user as a numeric user ID, not a nested user object. When has_profile is false, POST the complete profile payload and read response.profile on HTTP 201. When it is true, PUT the complete editable payload and read response.profile on HTTP 200. PATCH is not implemented. A duplicate POST returns 400; PUT before creation returns 404. Name/email/role are account details, not writable student-profile properties; /me/ is GET-only. Refresh current user/profile after saving to update has_profile and dashboard. Recommendations and saved scholarships also require a profile. Do not substitute dummy values after a missing-profile response.

## 5. Student pages and scholarship discovery

Path parameters such as {scholarship_id} must be replaced with actual IDs returned by the API, not assumed to start at 1.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/dashboard/student/ | Dashboard totals, profile strength, recommendations, deadlines, reminders |
| GET | /api/scholarships/ | Public verified scholarship list; authorized admins see all |
| GET | /api/scholarships/{scholarship_id}/ | Public verified scholarship details; authorized admins see all |
| GET | /api/scholarships/{scholarship_id}/criteria/ | Eligibility criteria list |
| GET | /api/scholarships/{scholarship_id}/documents/ | Required document list |
| GET | /api/eligibility/{scholarship_id}/ | Evaluate student eligibility |
| POST | /api/eligibility/{scholarship_id}/analysis/ | Save current additional-criteria analysis |
| GET | /api/eligibility/{scholarship_id}/analysis/ | Read saved analysis |
| GET | /api/recommendations/ | Generate current recommendations |
| POST | /api/recommendations/ | Generate and persist recommendation records |
| GET | /api/recommendations/saved/ | List saved scholarships |
| POST | /api/recommendations/saved/{scholarship_id}/ | Save a scholarship |
| DELETE | /api/recommendations/saved/{scholarship_id}/ | Unsave a scholarship |
| GET | /api/reminders/ | Read own deadline reminders |

**Current visibility rule (applies on the server):** anonymous users and students can discover only Active scholarships with deadlines today or later and latest verification status Verified. Pending, Rejected, Unverified, inactive or expired scholarships are excluded; direct detail, criteria/documents, eligibility check and saved analysis endpoints return 404 for hidden scholarships. Authorized admin readers see all records. A student cannot save a hidden scholarship. Do not use React-only filtering as access control.

The scholarship serializer includes scholarship_id, scholarship_name, provider_name, description, applicable_category, scholarship_status, amount, official_app_url, deadline, academic_requirement, income_limit, eligible_course, timestamps and verification_status. Verification status is different from scholarship_status.

Eligibility response keys: scholarship_id, scholarship_name, status, checks. Each check includes rule, result, reason and mandatory. Status values are eligible, not_eligible and needs_review. Check results include pass, fail and review. Do not present needs_review as confirmed eligibility.

Recommendation response keys: total_recommendations, recommendations, needs_review. Each recommendation includes identifiers, name, provider, amount, deadline, eligibility_status, verification_status, match_score and checks; ranked eligible recommendations include ranking. The persistence response can additionally include recommend_id.

Saved scholarships are a separate user action. POSTing the general recommendation endpoint does not mean every recommendation is bookmarked.

Student dashboard response keys: user, profile, today, profile_strength, stats, top_recommendations, upcoming_deadlines, reminders. Read profile_strength.percentage and its checklist instead of displaying hardcoded completion percentages. Stats: recommended, eligible, needs_review, saved, upcoming_deadlines.

Saved list response includes `total_saved` and `saved_scholarships`. Available items have `is_available: true`, `availability_reason: null`, plus scholarship details and eligibility score. A previously saved but now hidden scholarship remains a removable bookmark with `is_available: false`, `availability_reason`, `eligibility_status: "unavailable"`, `match_score: null` and `official_app_url: null`; do not link to its details or show it as eligible. Use DELETE to unsave the student's own hidden bookmark. Student dashboard saved count includes bookmarks, while upcoming deadlines/reminders exclude unavailable scholarships. Reminder list response includes `total_reminders` and `reminders` and excludes unavailable/cancelled items. Reminders are for saved scholarships, scheduled relative to the actual application deadline (seven and two days before), not relative to the bookmark date. A cancelled or unsaved item should not be displayed as an active reminder. A Sent record is not proof of inbox delivery.

Show source and official application links using backend values when available. Public student lists show only Verified records; label Unverified, Pending and Rejected in the authorized admin view. The backend does not submit scholarship applications; students apply using the official link.

## 6. Admin screens

All protected administrative APIs now use `IsScholarSpotAdmin`: authenticated, active, `role == "Admin"` AND `is_staff == true`. `IsAdminUser` alone is no longer used in the audited REST API code. A staff student or an admin without staff privileges receives 403; missing/invalid authentication (including inactive accounts under JWT) receives 401. Student UI routes are not authorization. Keep admin-only actions off student pages. Public scholarship reads remain separate.

### Dashboard and student management

| Method | Endpoint | Purpose / body |
|---|---|---|
| GET | /api/dashboard/admin/ | Overall admin statistics |
| GET | /api/admin/students/ | List student accounts |
| GET | /api/admin/students/{user_id}/ | View individual profile |
| PATCH | /api/admin/students/{user_id}/status/ | {"is_active": false} or {"is_active": true} |

Student list filter examples:

- ?search=test
- ?status=active or inactive or all
- ?profile=complete or incomplete or all (profile existence, not a separate verified completeness rating)
- ?page=2&page_size=20

Student list uses count, next, previous, results. Individual details include profile (null if missing). Status update returns message and student. Deactivation preserves records and invalidates refresh/password reset credentials. Inactive accounts cannot authenticate; reactivation does not recreate blacklisted refresh tokens. Previously issued access tokens are checked for active status; password-change revocation is a separate mechanism. Do not implement permanent deletion as a substitute.

Admin dashboard response keys: admin, today, stats, verification_statuses, import_statuses, recommendation_statuses, reminder_statuses, upcoming_deadlines, recent_imports. Use the actual response rather than placeholder cards.

### Scholarship management and verification

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/scholarships/create/ | Create |
| PUT/PATCH | /api/scholarships/{scholarship_id}/update/ | Update |
| DELETE | /api/scholarships/{scholarship_id}/delete/ | Delete |
| GET | /api/scholarships/{scholarship_id}/verification/ | Admin verification history |
| POST | /api/scholarships/{scholarship_id}/verification/ | Create verification decision |
| POST | /api/scholarships/{scholarship_id}/criteria/ | Add eligibility criterion |
| GET/PUT/PATCH/DELETE | /api/scholarships/{scholarship_id}/criteria/{criteria_id}/ | Criterion details, edits, removal |
| POST | /api/scholarships/{scholarship_id}/documents/ | Add required document |
| GET/PUT/PATCH/DELETE | /api/scholarships/{scholarship_id}/documents/{required_doc_id}/ | Document detail, edits, removal |

Example verification (sample only; do not mark real records verified without checking official evidence):

```json
{
  "verification_status": "Verified",
  "source_url": "https://example.com",
  "remarks": "Test verification only"
}
```

Verified requires source_url; Rejected requires remarks. For example state criterion:

```json
{
  "criteria_name": "Maharashtra domicile",
  "criteria_type": "state",
  "comparison_operator": "==",
  "is_mandatory": true,
  "state": "Maharashtra"
}
```

For example required document:

```json
{
  "document_name": "Income Certificate",
  "description": "Valid family income certificate",
  "is_mandatory": true
}
```

Required document management lists what the scholarship requires. It is not a student document upload feature.

### Imported scholarships

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/admin/imports/ | Pending imports by default |
| GET | /api/admin/imports/{pending_id}/ | Full collected record |
| PATCH | /api/admin/imports/{pending_id}/ | Correct pending record |
| POST | /api/admin/imports/{pending_id}/approve/ | Approve import |
| POST | /api/admin/imports/{pending_id}/reject/ | Reject import |

Filters: ?status=Pending, Approved, Rejected or all; ?search=...; ?page=...; ?page_size=....

List response is paginated. Detail includes raw_data and review information. Editable fields include scholarship_name, provider_name, description, applicable_category, scholarship_status, amount, official_app_url, deadline, academic_requirement, income_limit, eligible_course. Approve/reject requests need no body. Use confirmation before making review decisions. Only pending imports may be edited or reviewed. The approval response includes scholarship_id and review_status. Import approval does not independently verify authenticity or automatically create a Verified scholarship verification record.

## 7. Admin Reports (JSON, CSV, PDF)

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/admin/reports/ | List available reports and links |
| GET | /api/admin/reports/{report_type}/ | JSON report |
| GET | /api/admin/reports/{report_type}/csv/ | CSV download |
| GET | /api/admin/reports/{report_type}/pdf/ | PDF download |

Supported report_type values: students, scholarships, verifications, recommendations, imports, reminders.

Catalog returns reports[] with report_type, title, view_url, download_url (CSV) and pdf_url. The JSON detail returns report_type, report_title, generated_at, columns and rows. Row keys are section, metric and count.

Downloads need an admin access token. Do not open a protected download as a plain hyperlink and expect the Authorization header to be added automatically. Fetch the file as a Blob:

```js
export async function downloadReport(type, format, accessToken) {
  if (!["csv", "pdf"].includes(format)) throw new Error("Invalid format");

  const response = await fetch(
    `${import.meta.env.VITE_API_BASE_URL}/api/admin/reports/${encodeURIComponent(type)}/${format}/`,
    { headers: { Authorization: `Bearer ${accessToken}` } }
  );

  if (!response.ok) {
    throw new Error(`Report download failed: HTTP ${response.status}`);
  }

  const url = URL.createObjectURL(await response.blob());
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `scholarspot-${type}-report.${format}`;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
```

Reports describe the current stored data. They are aggregate statistics, not a historical date-range system or an individual student data export.

## 8. Admin notifications monitoring

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /api/admin/notifications/ | Read-only reminder monitoring |

`GET /api/admin/notifications/` requires an authorized admin JWT. No POST or settings write endpoint exists. Response: `count`, `next`, `previous`, `results`, `stats`, `schedule`. Each result has `id`, `student`, `scholarship`, `deadline`, `reminder`, `method`, `status`, `reminder_days_before`, `reminder_status`, `scheduled_at`, `sent_at`, `created_at`. `stats` contains total, pending, sent, failed, cancelled, expired for the full dataset, independent of filters. Filter `?status=pending` (not Scheduled), sent, failed, cancelled, expired, all; `?search=...`, `?page=2&page_size=20`. The confirmed schedule is `[7, 2]` days, intended delivery method Email, `dashboard_available: true`, `editable: false`. The current frontend's 14-day, Website delivery rows, and localStorage settings must not be represented as real server settings. Use `Pending` as the API status (Scheduled is an optional display label). See the Admin API guide for the full contract.

## 9. Joint integration checklist

- [ ] Confirm the partner's newest commits are available to the integration team.
- [ ] Ensure both applications run locally and the frontend origin is allowed by CORS.
- [ ] Register and log in as a test student; verify tokens and role routing.
- [ ] Create/update student profile and verify dashboard changes.
- [ ] Test scholarship details, criteria, documents and eligibility results.
- [ ] Generate recommendations, save/unsave scholarships and check reminders.
- [ ] Test email OTP and password reset with a test account; check the exact verify-otp route.
- [ ] Exercise authenticated password change for Student and Admin; verify that old tokens fail and new login works.
- [ ] Log in as a test admin; verify student authorization denial on admin-only APIs.
- [ ] Test admin scholarship CRUD, verification and criteria/document management on temporary records.
- [ ] Test imported scholarship review on temporary data only.
- [ ] Compare actual dashboard totals and reports; download and open CSV and PDF.
- [ ] Test hidden scholarship 404, unavailable saved bookmark removal, and admin notifications stats/search/filter/pagination.
- [ ] Run the complete Django test suite and the React production build.
- [ ] Review backend and frontend changes together before merging into the final faculty submission branch.

## 10. Handoff files and verification boundary

- [PASSWORD_RESET_AND_CHANGE_API.md](PASSWORD_RESET_AND_CHANGE_API.md): authentication flows and token revocation.
- [ELIGIBILITY_API.md](ELIGIBILITY_API.md): direct eligibility and persisted analysis.
- [RECOMMENDATIONS_AND_REMINDERS_API.md](RECOMMENDATIONS_AND_REMINDERS_API.md): recommendations, saved/unavailable records, reminders.
- [ADMIN_API.md](ADMIN_API.md): admin dashboard, management, reports and notifications.
- [LOCAL_SETUP_AND_INTEGRATION_TESTING.md](../guides/LOCAL_SETUP_AND_INTEGRATION_TESTING.md): local MySQL, environment, testing and branch workflow.
- [ERD_AND_DATA_DICTIONARY.md](../database/ERD_AND_DATA_DICTIONARY.md): unchanged 11 custom model tables and relationships.

The supplied local results reported 225 passing tests after scaffold cleanup, including 27 eligibility, 29 reminder, 11 password change, 9 admin permission, and 17 admin notification tests. The notification endpoint was also exercised over local HTTP with real database records. CI status, React wiring, final end-to-end test, production deployment, automatic scheduler execution and live email delivery after the latest changes remain separate verification tasks. No new DB migrations were needed for the recent changes. The scholarship fixture is now committed separately; its source data, verification and deadline validity still require review. Do not claim the full React workflow is complete.
