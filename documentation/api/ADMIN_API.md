# ScholarSpot — Admin API Integration

**Documentation update: 30 December 2026.** Backend contract baseline: supplied 28 December backend snapshot, identified as `29e85aa`; the owner reports `develop` now at `b08f4d7` (database fixtures and restore documentation added). The live repository was not independently fetched. Frontend integration is still in progress. The [backend audit](../testing/BACKEND_AUDIT_2026-12-28.md) reports 225 passing automated tests, 68 isolated API checks and 8 mocked collector checks; these do not prove production readiness or browser end-to-end acceptance.

**Handoff baseline:** 26 December 2026 — backend `develop` commit `29e85aa`; 225/225 local backend tests passed after cleanup. This guide reflects supplied views and test outputs, not an independently inspected live repository.

## 1. Authentication and role boundary

Use `POST /api/auth/login/` with email and password. Read `tokens.access`, `tokens.refresh` and `user.role`. Send `Authorization: Bearer <access-token>` on protected requests. All audited administrative REST endpoints use the shared `accounts.permissions.IsScholarSpotAdmin` class. It requires all four conditions:

- Authenticated user
- Active account
- `role = "Admin"`
- `is_staff = true`

Missing or invalid JWT (including inactive account) returns 401. A logged-in Student, even a staff Student, or an Admin without staff privilege returns 403. An admin frontend route is only a UI guard. Do not grant an admin role through public registration, fake demo access or client-side storage.

## 2. Dashboard

`GET /api/dashboard/admin/`

Top-level fields: `admin` (name, email, role), `today`, `stats`, `verification_statuses`, `import_statuses`, `recommendation_statuses`, `reminder_statuses`, `upcoming_deadlines`, `recent_imports`.

| Statistics key | Meaning |
|---|---|
| total_students | Student accounts |
| active_students, inactive_students | Active/inactive accounts |
| students_with_profiles, students_without_profiles | Profile existence |
| total_scholarships | All main scholarship records |
| open_scholarships | Active future-or-today, excluding Rejected; admin monitoring definition |
| expired_scholarships | Deadline before current local date |
| verified_scholarships, pending_verifications, unverified_scholarships, rejected_scholarships | Latest verification state per scholarship |
| pending_imports | Imports awaiting review |
| saved_scholarships | Stored Saved recommendation records |
| pending_reminders, sent_reminders, failed_reminders | Delivery record counts |

Dashboard open_scholarships is an admin monitoring measure, not identical to the public verified-only list. Upcoming deadlines are up to ten open records with deadline within 30 days; keys include scholarship_id, scholarship_name, provider_name, deadline and current_verification_status. Recent imports (up to five) include pending_id, scholarship_name, source_name, review_status and collected_at. The status summary dictionaries use the real database status labels.

## 3. Student management

| Method | Path | Contract |
|---|---|---|
| GET | /api/admin/students/ | Paginated student list |
| GET | /api/admin/students/{user_id}/ | Student and profile detail |
| PATCH | /api/admin/students/{user_id}/status/ | Body: {"is_active": true} or false |

Use `user_id` from the row, not profile student_id. List filters: `search` (name/email), `status=active|inactive|all`, `profile=complete|incomplete|all` (profile existence), `page`, `page_size` (default 20, max 100). Example: `/api/admin/students/?search=test&status=active&page=1&page_size=20`.

List envelope: count, next, previous, results. Typical fields: user_id, name, email, role, is_active, has_profile. Detail adds profile object (or null). Success PATCH returns message and student. Ask for confirmation before deactivating; records are retained. Deactivation invalidates reset and refresh credentials and prevents inactive login/API access. No hard-delete student endpoint is defined.

## 4. Scholarship administration

| Method | Path | Behavior |
|---|---|---|
| GET | /api/scholarships/ | Authorized admin sees all scholarships |
| GET | /api/scholarships/{scholarship_id}/ | Authorized admin sees all |
| POST | /api/scholarships/create/ | Create |
| PUT/PATCH | /api/scholarships/{scholarship_id}/update/ | Replace/edit |
| DELETE | /api/scholarships/{scholarship_id}/delete/ | Delete (confirm destructive action) |
| GET/POST | /api/scholarships/{scholarship_id}/verification/ | View history/create verification |
| GET/POST | /api/scholarships/{scholarship_id}/criteria/ | List/add criterion |
| GET/PUT/PATCH/DELETE | /api/scholarships/{scholarship_id}/criteria/{criteria_id}/ | Read/edit/delete criterion |
| GET/POST | /api/scholarships/{scholarship_id}/documents/ | List/add required document |
| GET/PUT/PATCH/DELETE | /api/scholarships/{scholarship_id}/documents/{required_doc_id}/ | Read/edit/delete document |

Public readers may GET only currently available verified scholarships and their criteria/documents. All writes and verification history require authorized admin. Do not send client-selected verification reviewer ID; backend sets request.user.

Example synthetic create payload:

```json
{
  "scholarship_name": "[DEMO] Academic Support",
  "provider_name": "ScholarSpot Demo Provider",
  "description": "Demonstration only; not a real award.",
  "applicable_category": "SC",
  "scholarship_status": "Active",
  "amount": 25000,
  "official_app_url": null,
  "deadline": "2027-02-01",
  "academic_requirement": "Minimum 65 percent",
  "income_limit": 300000,
  "eligible_course": "MCA"
}
```

Use actual serializer validation. Amount and income limits can be nullable; decimals may be JSON strings. Date inputs use YYYY-MM-DD. Verification is separate from scholarship_status. A new record is unverified until the latest decision is Verified. Example verification body: {"verification_status":"Verified","source_url":"https://example.com","remarks":"Synthetic local test only"}. For real records use checked official evidence, not the illustrative link. The supplied prior contract requires source_url for Verified and remarks for Rejected.

Criterion example: {"criteria_name":"Maharashtra domicile","criteria_type":"state","comparison_operator":"==","is_mandatory":true,"state":"Maharashtra"}. Supported types/operators must follow the current serializer. Document example: {"document_name":"Income Certificate","description":"Valid income proof","is_mandatory":true}. Required documents are descriptions of provider requirements, not a student file-upload workflow.

## 5. Imported scholarship review

| Method | Path |
|---|---|
| GET | /api/admin/imports/ |
| GET/PATCH | /api/admin/imports/{pending_id}/ |
| POST | /api/admin/imports/{pending_id}/approve/ |
| POST | /api/admin/imports/{pending_id}/reject/ |

List is paginated, defaults to Pending. Filters: status=Pending, Approved, Rejected or all; search by scholarship/provider/source; page, page_size. Actual IDs come from results, not hardcoded 1. Detail contains source, raw data, collected scholarship fields, review state and audit references. Only Pending rows may be edited or reviewed. Bind editable fields to the current PendingScholarshipUpdateSerializer; avoid PATCHing reviewed_by, reviewed_at, approved_scholarship or review_status manually. Approve/reject take no body. Approve returns message, pending_id, scholarship_id, scholarship_name, review_status; reject returns message, pending_id, review_status.

Import approval does not itself validate authenticity or create a Verified decision. Verify the resulting main scholarship separately before public visibility.

## 6. Reports (JSON, CSV, PDF)

| Method | Path | Response |
|---|---|---|
| GET | /api/admin/reports/ | reports[] |
| GET | /api/admin/reports/{report_type}/ | JSON statistical report |
| GET | /api/admin/reports/{report_type}/csv/ | CSV file |
| GET | /api/admin/reports/{report_type}/pdf/ | PDF file |

Types: students, scholarships, verifications, recommendations, imports, reminders. Catalog fields: report_type, title, view_url, download_url (CSV), pdf_url. JSON detail has report metadata and rows; each row: section, metric, count. Use returned links; all formats require bearer auth. Download binary files using Fetch/Blob, not a naked hyperlink that lacks the authorization header. On non-2xx, show an error rather than downloading error JSON with a PDF filename.

```js
async function downloadReport(path, accessToken, filename) {
  const res = await fetch(import.meta.env.VITE_API_BASE_URL + path, {
    headers: { Authorization: `Bearer ${accessToken}` },
  });
  if (!res.ok) throw new Error(`Report download failed: ${res.status}`);
  const fileUrl = URL.createObjectURL(await res.blob());
  const a = document.createElement("a");
  a.href = fileUrl;
  a.download = filename;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(fileUrl), 1000);
}
```

These are statistical reports of stored data, not raw student-data exports or a historical date-range system.

## 7. NEW: Admin notifications monitoring

`GET /api/admin/notifications/` — authenticated authorized admin only, read-only; POST is 405. Uses existing DEADLINE_REMINDER records. Do not confuse with Student `GET /api/reminders/`.

Supported query parameters:

| Parameter | Value |
|---|---|
| status | all, pending, sent, failed, cancelled, expired (case-insensitive) |
| search | Student name or scholarship name |
| page | Page number |
| page_size | Default 20, max 100 |

Example: `/api/admin/notifications/?status=pending&search=demo&page=1&page_size=20`. Invalid status returns 400 with status field error. `Scheduled` is not an API status; map it to Pending if using a Scheduled display label.

Verified response shape (illustrative values):

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "student": "Demo Student",
      "scholarship": "[DEMO] Academic Support",
      "deadline": "2027-01-15",
      "reminder": "7 Days Before",
      "method": "Email",
      "status": "Pending",
      "reminder_days_before": 7,
      "reminder_status": "Active",
      "scheduled_at": "2027-01-08T09:00:00+05:30",
      "sent_at": null,
      "created_at": "2026-12-26T10:00:00+05:30"
    }
  ],
  "stats": {
    "total": 1,
    "pending": 1,
    "sent": 0,
    "failed": 0,
    "cancelled": 0,
    "expired": 0
  },
  "schedule": {
    "days_before": [7, 2],
    "delivery_method": "Email",
    "dashboard_available": true,
    "editable": false
  }
}
```

Frontend mapping for AdminNotifications.jsx:

- Replace static reminders state with results returned by API. Axios users read response.data.results; Fetch helpers returning JSON read data.results.
- Use stats.total, stats.sent, stats.pending, stats.failed, stats.cancelled and stats.expired for cards; counts are global and unchanged by filtering. count is filtered record count, not page length.
- Use the returned student, scholarship, deadline, reminder, method and status for table columns.
- Show only actual 7 and 2 day schedule; discard hardcoded 14 days. Remove misleading mutable localStorage schedule/settings and show read-only settings when editable is false.
- Add Cancelled and Expired filters. Preserve search/filter in paging; reset page to one when filters change.
- Email is the intended delivery method; dashboard display is not another independent delivery row. Sent means the backend accepted the email, not necessarily inbox receipt or read. The read-only endpoint never triggers sends.

Live HTTP check reported 2 pending reminders, 0 sent/failed/cancelled/expired, schedule [7, 2], editable false, and correct pending filter. This verifies the database/API connection at that time, not the React screen or background scheduling.

## 8. Admin UI scope and acceptance

The inspected frontend also contains ManageApplications.jsx and AdminSettings.jsx. No application-submission tracking API, student-document upload API, global notification-settings write API or general account-preference API was established in the supplied backend. Do not present them as working MySQL features. If ManageApplications is intended for importer review, align labels/actions with /api/admin/imports/ after agreeing with the project owner. Password change for AdminSettings uses the shared authenticated change-password endpoint. The project links to provider application URLs; it does not submit applications itself.

Acceptance checks: full admin login, unauthorized 401, staff Student 403, non-staff Admin 403, active Admin sees unverified rows, student cannot see them; perform CRUD only on demo data; verify/import review; download CSV/PDF and open; compare dashboard and report metrics; search and paginate reminders; confirm settings read-only. The reported nine admin-permission tests and seventeen admin-notification tests passed as part of the 225-test suite. React integration and CI status remain to be verified.
