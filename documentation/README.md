# ScholarSpot project documentation

## Current documentation set

Updated 30 December 2026. These files consolidate the December 26 handoff and December 28 backend audit. The API route methods and custom-model inventory were cross-checked with the supplied backend source. They are not a live audit of the latest GitHub checkout or the partner's unpushed frontend changes.

| Area | Document |
|---|---|
| Complete frontend/API contract | [API integration guide](api/API_INTEGRATION_GUIDE.md) |
| Authentication and account security | [Password reset and change API](api/PASSWORD_RESET_AND_CHANGE_API.md) |
| Eligibility and explanations | [Eligibility API](api/ELIGIBILITY_API.md) |
| Recommendations, saved items and reminders | [Recommendations and reminders API](api/RECOMMENDATIONS_AND_REMINDERS_API.md) |
| Admin management, reports and notifications | [Admin API](api/ADMIN_API.md) |
| Relational model and field dictionary | [ERD and data dictionary](database/ERD_AND_DATA_DICTIONARY.md) |
| Editable ER diagram | [Mermaid ERD](database/ERD.mmd) |
| Local development and integration acceptance | [Setup and integration testing](guides/LOCAL_SETUP_AND_INTEGRATION_TESTING.md) |
| Historical independent backend audit | [Backend audit report (28 December)](testing/BACKEND_AUDIT_2026-12-28.md) |
| Reproducible database setup (already tracked) | [Database setup](../database/demo_data/DATABASE_SETUP.md) |
| Existing Git workflow (already tracked) | [Git workflow](git_banching_workflow.md) |

## Baseline and status

- Backend source audited: archive identifying develop commit 29e85aa. The owner subsequently reported develop at b08f4d7 (data fixtures and setup guide).
- Existing audit: 225 automated tests, 68 API/behavior checks, and 8 mocked collector checks passed using an isolated SQLite configuration. Previous local MySQL tests were separately reported by the owner. The partner's complete end-to-end flow is not yet accepted.
- The scholarship dataset was restored in a dedicated clean MySQL schema (16 scholarships, 80 criteria, 79 document requirements reported). Verification records require source review, and real deadlines must remain accurate.
- The project implements rule-based eligibility and ranked recommendations with explanations; it does not claim a trained predictive ML model or guaranteed scholarship approval.
- React connects to Django REST APIs; Django alone connects to MySQL. The remote integration connection is private and temporary. No access tokens, passwords, private connection addresses, real student records or raw database dumps belong in Git.

## Maintenance

Use this set instead of committing old duplicated Markdown versions or nested handoff ZIPs. Keep DATABASE_SETUP.md and its restoration helper under database/demo_data, where they are already tracked. Treat the audit as a dated record, not a claim about future builds. Review documentation after every API/schema change; update integration acceptance results only after testing both student and admin flows. Do not overwrite the partner's existing code or the repository README when adding this documentation.
