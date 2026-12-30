# ScholarSpot — Recommendations, Saved Scholarships and Student Reminders

**Documentation update: 30 December 2026.** Backend contract baseline: supplied 28 December backend snapshot, identified as `29e85aa`; the owner reports `develop` now at `b08f4d7` (database fixtures and restore documentation added). The live repository was not independently fetched. Frontend integration is still in progress. The [backend audit](../testing/BACKEND_AUDIT_2026-12-28.md) reports 225 passing automated tests, 68 isolated API checks and 8 mocked collector checks; these do not prove production readiness or browser end-to-end acceptance.

**Handoff baseline:** 26 December 2026 — `develop` commit `29e85aa` (cleanup); 225/225 local backend tests passed after cleanup. Frontend commit last inspected: `5fe88bc`; fetch current branches before integration.


**Audience:** Frontend development partner
**Local base URL:** `http://127.0.0.1:8000`
**Module:** Explainable rule-based scholarship recommendations

## 1. Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/recommendations/` | Calculate fresh recommendations without modifying the database |
| POST | `/api/recommendations/` | Calculate and save/update recommendations |

Both methods require a logged-in Student account and a completed student profile. The backend uses the authenticated student's stored profile.

Example request:

```http
GET /api/recommendations/
Authorization: Bearer <access_token>
```

To save results:

```http
POST /api/recommendations/
Authorization: Bearer <access_token>
Content-Type: application/json

{}
```

No student ID, scholarship ID or profile data is required in the request body.

## 2. Response format

GET success — HTTP 200. Illustrative one-scholarship response (the checks array is shortened for readability; actual results contain all checks):

```json
{
  "total_recommendations": 1,
  "recommendations": [
    {
      "scholarship_id": 1,
      "scholarship_name": "[DEMO] Academic Excellence",
      "provider_name": "Test Provider",
      "amount": 35000.0,
      "deadline": "2027-12-31",
      "eligibility_status": "eligible",
      "verification_status": "Verified",
      "match_score": 100.0,
      "checks": [
        {
          "rule": "category",
          "result": "pass",
          "reason": "Student category matches.",
          "mandatory": true
        }
      ],
      "ranking": 1
    }
  ],
  "needs_review": []
}
```

POST returns the same structure with an additional top-level message:

```json
{
  "message": "Recommendations saved successfully."
}
```

The POST response also includes a `recommend_id` for each stored recommendation or manual-review item. The GET response does not generate this database record ID.

If no scholarship matches:

```json
{
  "total_recommendations": 0,
  "recommendations": [],
  "needs_review": []
}
```

An empty recommendation list is a successful result, not an error.

### Fields

| Field | Meaning |
|---|---|
| `scholarship_id` | Scholarship database identifier |
| `amount` | Recorded scholarship amount, or null when unspecified |
| `deadline` | Application deadline in YYYY-MM-DD format |
| `match_score` | Percentage of evaluated checks that passed, rounded to two decimal places |
| `eligibility_status` | eligible or needs_review |
| `verification_status` | Latest stored verification state; current eligible candidates are Verified |
| `ranking` | 1-based position in the eligible recommendations list |
| `checks` | Individual outcomes and reasons from the eligibility engine |
| `recommend_id` | Database ID returned after POST persistence |

Items requiring manual review are returned separately in `needs_review`. They do not have an eligible recommendation ranking.

## 3. Filtering and ranking

The system includes only Active scholarships whose deadlines have not passed and whose latest verification state is Verified. It checks the student's saved category, course, family income, academic percentage and additional known requirements using the existing eligibility engine.

- Any failed mandatory requirement excludes a scholarship from recommendations.
- Unresolved mandatory requirements go into the separate manual-review list.
- Pending, Rejected, Unverified, inactive and expired scholarships are excluded from candidate generation.
- Eligible scholarships are ranked using the following deterministic order:
  1. All public candidates are Verified (the old mixed-state priority is no longer meaningful).
  2. Higher match score.
  3. Higher known scholarship amount; unspecified amounts last.
  4. Earlier deadline.
  5. Scholarship ID as a stable tie-breaker.

The match score is not an approval probability. All matching mandatory rules can produce a 100% score; amount and deadline then act as ranking tie-breakers. A high amount cannot override a failed mandatory eligibility rule.

Verification status and student eligibility are separate. Under the current verified-only policy, unverified candidates no longer appear in recommendation or manual-review lists. Needs review means unresolved eligibility requirements for a visible Verified scholarship, not pending scholarship verification.

## 4. Persistence

POST saves current eligible recommendations and manual-review items using one record per student and scholarship. Repeated requests update the same records rather than creating duplicates.

When a previously stored non-saved recommendation no longer matches, its status becomes `Not Recommended` and its ranking and match score are cleared. Bookmark records with `recommend_status='Saved'` are preserved during recommendation refresh. These inactive rows are not included in the current GET or POST result.

GET calculates fresh results from the current saved data and does not persist or alter records.

## 5. Error handling

| HTTP status | Meaning |
|---|---|
| 200 | Request successful (including zero recommendations) |
| 401 | Missing or invalid access token |
| 403 | Non-student account |
| 404 | Student profile missing |

Example errors use Django REST Framework's `detail` field:

```json
{"detail":"Only students can access recommendations."}
```

```json
{"detail":"Please complete your student profile first."}
```

## 6. Frontend integration checklist

- Authenticate using the student's JWT access token.
- Call GET to display the current personalized list.
- Use POST when a generated list needs to be saved.
- Render results in returned ranking order.
- Display amount, deadline, score, verification state and eligibility reasons.
- Keep manual-review items visually distinct from eligible recommendations.
- Treat an empty list as a valid outcome.
- Refresh recommendations after a student updates their profile.
- Never represent a match score as the chance of obtaining an award.
- Only verified and currently available public scholarships are returned by fresh recommendation generation.

## 7. Saved scholarships

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/recommendations/saved/` | List own bookmarks (`total_saved`, `saved_scholarships`) |
| POST | `/api/recommendations/saved/{scholarship_id}/` | Bookmark a visible scholarship and schedule reminders |
| DELETE | `/api/recommendations/saved/{scholarship_id}/` | Remove own bookmark and cancel associated active reminders |

Use the real scholarship ID, not `recommend_id`. Both mutation routes use the authenticated profile. POST needs no profile ID or scholarship body; returns `message`, `scholarship_id`, `recommend_id`, `is_saved: true`, `reminders`. DELETE returns `message`, `scholarship_id`, `is_saved: false`, `cancelled_reminders`.

Available saved items include scholarship serializer fields, `recommend_id`, `is_saved: true`, `is_available: true`, `availability_reason: null`, `eligibility_status` and `match_score`. Hidden previously saved items are returned as minimal bookmarks, with ID/name, recommend ID, `is_saved: true`, `is_available: false`, an `availability_reason`, `eligibility_status: "unavailable"`, `match_score: null`, `official_app_url: null`. Do not render missing fields as fake zeros, link to unavailable scholarship pages or treat these as eligible. The student's own hidden bookmark can still be removed; students cannot access another student's hidden records by ID.

Saving a new unavailable scholarship returns 404. Repeated saves and refreshes must not duplicate records. Both Student and Admin UIs should distinguish bookmark status from general recommendation status.

## 8. Student dashboard and reminders

`GET /api/dashboard/student/` returns `user`, `profile` (null if absent), `today`, `profile_strength`, `stats`, `top_recommendations`, `upcoming_deadlines`, `reminders`. Profile strength fields: `percentage`, `is_complete`, `checklist[]` (`name`, `complete`). Stats: recommended, eligible, needs_review, saved, upcoming_deadlines. A user without profile can still obtain an empty dashboard. Top recommendations are the top three eligible results. Deadlines are for available saved scholarships; `days_remaining` uses backend local date. Saved count includes unavailable bookmarks.

`GET /api/reminders/` returns `total_reminders` and `reminders`. Item fields include `reminder_id`, `student`, `scholarship`, `scholarship_name`, `deadline`, `reminder_days_before`, `reminder_status`, `message`, `status`, `scheduled_at`, `sent_at`, `created_at`. Display backend date/time in local format. `status`: Pending, Sent, Failed, Cancelled, Expired. `reminder_status` is lifecycle status, not the delivery status. Student reminders exclude cancelled and unavailable scholarships. Schedule: 7 and 2 days before deadline at 09:00 backend local timezone (Asia/Kolkata in supplied settings); past 7-day slot is skipped and late 2-day reminders may be immediately due. Old overlapping 7-day reminder is cancelled. Unsaving or verification loss prevents sending; actual delivery is performed by a separate management command, not GET APIs. No separate 14-day, Website or editable global schedule exists.

## 9. Test and operational status

Supplied tests confirmed current verified-only candidate policy, saved bookmark isolation/refresh preservation, unavailable removal, reminder scheduling, duplicate prevention, failure handling and hiding unavailable records. 29 reminder tests passed; complete local suite: 225/225 after cleanup. A simulated failure warning during tests was expected. The local notification API was also tested over HTTP. Actual SMTP inbox delivery and automatic scheduler execution are separate checks; do not equate database Sent with receipt. The project uses a rule-based explainable matching engine, not a guaranteed award prediction.
