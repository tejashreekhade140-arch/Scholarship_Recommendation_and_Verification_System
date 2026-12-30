# ScholarSpot — Eligibility and Saved Analysis API

**Documentation update: 30 December 2026.** Backend contract baseline: supplied 28 December backend snapshot, identified as `29e85aa`; the owner reports `develop` now at `b08f4d7` (database fixtures and restore documentation added). The live repository was not independently fetched. Frontend integration is still in progress. The [backend audit](../testing/BACKEND_AUDIT_2026-12-28.md) reports 225 passing automated tests, 68 isolated API checks and 8 mocked collector checks; these do not prove production readiness or browser end-to-end acceptance.

**Handoff baseline:** 26 December 2026 — `develop` commit `29e85aa` (cleanup); 225/225 local backend tests passed after cleanup. Frontend commit last inspected: `5fe88bc`; fetch current branches before integration.


**Audience:** Frontend development partner
**Local base URL:** `http://127.0.0.1:8000`
**Module:** Rule-based scholarship eligibility assessment

## 1. Endpoint

| Method | Path | Authentication |
|---|---|---|
| GET | `/api/eligibility/<scholarship_id>/` | Student JWT access token |
| GET | `/api/eligibility/<scholarship_id>/analysis/` | Retrieve saved analysis for own profile |
| POST | `/api/eligibility/<scholarship_id>/analysis/` | Recalculate and persist analysis for own profile |

Example:

```http
GET /api/eligibility/1/
Authorization: Bearer <access_token>
```

No request body is needed. The backend uses the authenticated student's saved profile; the frontend must not send another student's ID or profile to the eligibility endpoint.

The student must first register or log in and create a profile through the existing `/api/auth/student-profile/` API. The scholarship must be Active, not expired (deadline >= backend local date), and its latest verification must be Verified. All three endpoints enforce this visibility rule. Pending, Unverified, Rejected, inactive and expired scholarships return 404, not an eligibility result.

## 2. Successful response

HTTP 200. Example (illustrative scholarship):

```json
{
  "scholarship_id": 1,
  "scholarship_name": "[DEMO] Academic Excellence",
  "status": "eligible",
  "checks": [
    {
      "rule": "status",
      "result": "pass",
      "reason": "Scholarship is active.",
      "mandatory": true
    },
    {
      "rule": "deadline",
      "result": "pass",
      "reason": "Application deadline is valid.",
      "mandatory": true
    },
    {
      "rule": "category",
      "result": "pass",
      "reason": "Student category matches.",
      "mandatory": true
    },
    {
      "rule": "course",
      "result": "pass",
      "reason": "Student course matches.",
      "mandatory": true
    },
    {
      "rule": "income",
      "result": "pass",
      "reason": "Family income is within the limit.",
      "mandatory": true
    },
    {
      "rule": "academic_score",
      "result": "pass",
      "reason": "Student meets the minimum 65% requirement.",
      "mandatory": true
    }
  ]
}
```

### Eligibility status values

| Value | Meaning |
|---|---|
| `eligible` | All evaluated mandatory rules passed. |
| `not_eligible` | At least one mandatory rule failed. |
| `needs_review` | No mandatory rule failed, but at least one mandatory rule needs manual review. |

An HTTP 200 response means the assessment request succeeded. It does not mean that the student is eligible. Always read the response's `status` value.

Each individual check has a `result` of `pass`, `fail`, or `review`. Display the returned reason. Optional criteria do not control the final status.

## 3. Error responses

| HTTP status | Meaning | Frontend action |
|---|---|---|
| 401 | Missing or invalid authentication | Ask the user to log in again. |
| 403 | Account is not a Student | Show the access restriction. |
| 404 | Student profile missing, scholarship missing or unavailable | Show the backend message; guide the student to complete the profile when required. |

Known application errors:

```json
{"error":"Only students can check eligibility."}
```

```json
{"error":"Please complete your student profile first."}
```

A missing scholarship or authentication error may use the standard Django REST Framework `detail` format instead of `error`.

## 4. Current eligibility rules

| Requirement | Evaluation |
|---|---|
| Scholarship status | Must be Active (case-insensitive). |
| Deadline | Must be today or a future date according to the backend's current local date. |
| Category | Exact normalized match against the stored category or a supported all/any value. |
| Course | Exact normalized match against the stored course or a supported all/any value. |
| Family income | Must not exceed the stored income limit. The limit is inclusive. |
| Academic score | Must meet the stored minimum percentage, where a supported requirement format is present. The minimum is inclusive. |
| Additional criteria | Supported criteria are evaluated; mandatory unsupported/ambiguous rules require review. A verified `state` criterion using `==` and `state: "Maharashtra"` is covered by the supplied tests. Do not guess supported types/operators; use current criteria serializer. |

Student profile data uses percentage (0–100) for academic score. Negative family income is rejected by the profile serializer. The API does not automatically convert CGPA to percentage.

The current engine recognizes simple academic text such as `Minimum 65 percent` and `At least 60%`. Complex text, missing academic requirements, missing course or income requirements, and unsupported additional criteria need manual review. Category and course values are normalized for case and whitespace; comma, semicolon, slash and pipe-separated lists are supported.

## 5. Saved additional-criteria analysis

- `GET /api/eligibility/{scholarship_id}/analysis/` reads prior stored records. It does not recalculate or write; if no record exists, `saved_checks` is 0, `overall_status` is null and `analysis` is empty.
- `POST /api/eligibility/{scholarship_id}/analysis/` calculates current results and saves them. Send `{}` or no additional profile inputs; the authenticated student and path ID are authoritative. The response includes `message: "Eligibility analysis calculated successfully."` and the result produced by the service. After POST, use GET to display the canonical stored view.
- The general GET eligibility check calculates eligibility without writing analysis records. No duplicate stored records on rerun per the tested implementation. Analysis is isolated by student's profile.

Example GET response (illustrative):

```json
{
  "scholarship_id": 1,
  "scholarship_name": "[DEMO] Academic Excellence",
  "saved_checks": 1,
  "overall_status": "eligible",
  "analysis": [
    {
      "check_id": 1,
      "criteria_id": 3,
      "actual_value": "Maharashtra",
      "expected_value": "Maharashtra",
      "explanation": "Illustrative explanation",
      "result_status": "pass",
      "overall_status": "eligible",
      "created_at": "2026-12-26T10:00:00+05:30"
    }
  ]
}
```

Only actual additional criteria are stored as analysis rows; baseline evaluation details come from the normal eligibility endpoint. GET is not a substitute for POST when profile/criteria changed.

## 6. Frontend integration checklist

1. Display a scholarship's details and a **Check Eligibility** action for authenticated students.
2. Use the scholarship ID from the scholarship API.
3. Call the GET endpoint using the student's bearer access token.
4. Show a clear loading state.
5. Display the returned eligibility status and each check's reason.
6. Distinguish missing profile (complete profile) from missing scholarship.
7. Re-run eligibility after a student edits their saved profile.
8. Never treat a successful API request or a positive result as guaranteed scholarship approval. The actual provider determines final eligibility and award.

## 7. Latest verification status

27 eligibility tests passed after enforcing visibility (including hidden/expired/unverified/pending access and saved analysis isolation); full post-cleanup suite: 225/225. Source: commit `c97ccff` and supplied local test results. The frontend integration is not independently verified. The engine assesses self-reported profile data against stored rules, not a guarantee of provider approval or authenticated student documents. Complex academic requirements such as CGPA may require review; do not invent a percentage conversion.
