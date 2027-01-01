# ScholarSpot — ERD and Data Dictionary (Updated Handoff)

**Documentation update: 30 December 2026.** Backend contract baseline: supplied 28 December backend snapshot, identified as `29e85aa`; the owner reports `develop` now at `b08f4d7` (database fixtures and restore documentation added). The live repository was not independently fetched. Frontend integration is still in progress. The [backend audit](../testing/BACKEND_AUDIT_2026-12-28.md) reports 225 passing automated tests, 68 isolated API checks and 8 mocked collector checks; these do not prove production readiness or browser end-to-end acceptance.

**Handoff baseline:** 26 December 2026 — `develop` commit `29e85aa` (cleanup); 225/225 local backend tests passed after cleanup. Frontend commit last inspected: `5fe88bc`; fetch current branches before integration.

**Scholarship Recommendation and Eligibility Verification System**

## 1. Scope and verification basis

This document follows the supplied Django schema audit dated 19 December 2026 and the supplied current model inventory. The audit contains 11 custom model tables, 117 fields and 15 foreign-key columns. The nine approved business entities retain their original numbering; entities 10 and 11 are supporting implementation entities. This is the model-level relational design, not an inventory of Django-managed authentication, permission, token-blacklist, session and migration tables.

The original Miro screenshots are low-resolution. Individual original attributes could not be reliably read from them. The exact column/type/nullability values below therefore come from the audit rather than guessed readings of the screenshots. The audit lists per-field keys and Django-derived MySQL types, but not all database-level constraints, indexes, defaults or deletion rules. The owner subsequently checked that all 11 custom model tables exist in MySQL (case-insensitive comparison on Windows); NUMERIC and DECIMAL are equivalent type notation. Re-check physical constraints/defaults/indexes on the target database before claiming an independently verified as-built schema. The recommendation composite uniqueness rule is additionally supported by the supplied applied migration output.

## 2. Entity inventory

| No. | Table | Fields | Role |
|---:|---|---:|---|
| 1 | USER | 12 | Main business entity |
| 2 | STUDENT_PROFILE | 9 | Main business entity |
| 3 | SCHOLARSHIP | 14 | Main business entity |
| 4 | SCHOLARSHIP_VERIFICATION | 9 | Main business entity |
| 5 | RECOMMENDATION | 8 | Main business entity |
| 6 | ELIGIBILITY_ANALYSIS | 10 | Main business entity |
| 7 | DEADLINE_REMINDER | 10 | Main business entity |
| 8 | ELIGIBILITY_CRITERIA | 8 | Main business entity |
| 9 | REQUIRED_DOCUMENT | 5 | Main business entity |
| 10 | PASSWORD_RESET_OTP | 12 | Supporting implementation entity |
| 11 | PENDING_SCHOLARSHIP | 20 | Supporting implementation entity |

## 3. Relationship diagram

The diagram shows primary keys, foreign keys and the individually unique email column. Other columns are listed in the complete data dictionary below. 0..1 means optional one; 0..N means optional many. Dashed relationships are non-identifying: the child uses its own primary key. The matching [ERD.mmd](ERD.mmd) source is supplied separately for reuse in a Mermaid-compatible diagram tool. Copy the relationships into the existing Miro board if required.

```mermaid
erDiagram
    USER ||..o| STUDENT_PROFILE : has
    USER ||..o| PASSWORD_RESET_OTP : reset_record
    USER ||..o{ SCHOLARSHIP_VERIFICATION : records
    SCHOLARSHIP ||..o{ SCHOLARSHIP_VERIFICATION : has_history
    SCHOLARSHIP ||..o{ ELIGIBILITY_CRITERIA : defines
    SCHOLARSHIP ||..o{ REQUIRED_DOCUMENT : requires
    STUDENT_PROFILE ||..o{ RECOMMENDATION : receives
    SCHOLARSHIP ||..o{ RECOMMENDATION : recommended_in
    STUDENT_PROFILE ||..o{ ELIGIBILITY_ANALYSIS : has_analysis
    SCHOLARSHIP ||..o{ ELIGIBILITY_ANALYSIS : evaluated_in
    ELIGIBILITY_CRITERIA ||..o{ ELIGIBILITY_ANALYSIS : evaluates
    STUDENT_PROFILE ||..o{ DEADLINE_REMINDER : receives_reminder
    SCHOLARSHIP ||..o{ DEADLINE_REMINDER : has_reminders
    USER o|..o{ PENDING_SCHOLARSHIP : reviews
    SCHOLARSHIP o|..o{ PENDING_SCHOLARSHIP : result_of_import
    USER {
        int user_id PK
        varchar email UK
    }
    STUDENT_PROFILE {
        int student_id PK
        int user_id FK, UK
    }
    SCHOLARSHIP {
        int scholarship_id PK
    }
    SCHOLARSHIP_VERIFICATION {
        int verification_id PK
        int scholarship_id FK
        int user_id FK
    }
    RECOMMENDATION {
        int recommend_id PK
        int student_id FK
        int scholarship_id FK
    }
    ELIGIBILITY_ANALYSIS {
        int check_id PK
        int student_id FK
        int scholarship_id FK
        int criteria_id FK
    }
    DEADLINE_REMINDER {
        int reminder_id PK
        int student_id FK
        int scholarship_id FK
    }
    ELIGIBILITY_CRITERIA {
        int criteria_id PK
        int scholarship_id FK
    }
    REQUIRED_DOCUMENT {
        int required_doc_id PK
        int scholarship_id FK
    }
    PASSWORD_RESET_OTP {
        bigint id PK
        int user_id FK, UK
    }
    PENDING_SCHOLARSHIP {
        int pending_id PK
        int reviewed_by_id FK
        int approved_scholarship_id FK
    }
```

### Relationship reference for Miro

| Parent | Child | FK on child | Meaning |
|---|---|---|---|
| USER | STUDENT_PROFILE | user_id | One user has zero or one profile; each profile belongs to exactly one user. |
| USER | PASSWORD_RESET_OTP | user_id | One user has zero or one OTP record; each OTP record belongs to exactly one user. |
| USER | SCHOLARSHIP_VERIFICATION | user_id | One user can record many verifications; each verification references one user. |
| SCHOLARSHIP | SCHOLARSHIP_VERIFICATION | scholarship_id | One scholarship can have many verification records. |
| SCHOLARSHIP | ELIGIBILITY_CRITERIA | scholarship_id | One scholarship can define many criteria. |
| SCHOLARSHIP | REQUIRED_DOCUMENT | scholarship_id | One scholarship can require many documents. |
| STUDENT_PROFILE | RECOMMENDATION | student_id | One profile can have many recommendation records. |
| SCHOLARSHIP | RECOMMENDATION | scholarship_id | One scholarship can be recommended to many profiles. |
| STUDENT_PROFILE | ELIGIBILITY_ANALYSIS | student_id | One student profile can have many stored analyses. |
| SCHOLARSHIP | ELIGIBILITY_ANALYSIS | scholarship_id | One scholarship can appear in many stored analyses. |
| ELIGIBILITY_CRITERIA | ELIGIBILITY_ANALYSIS | criteria_id | One criterion can have many analysis rows; every analysis row references a criterion. |
| STUDENT_PROFILE | DEADLINE_REMINDER | student_id | One student profile can receive many reminders. |
| SCHOLARSHIP | DEADLINE_REMINDER | scholarship_id | One scholarship can have many students’ reminders. |
| USER | PENDING_SCHOLARSHIP | reviewed_by_id | One user can review many imports; a pending import may have no reviewer. |
| SCHOLARSHIP | PENDING_SCHOLARSHIP | approved_scholarship_id | A pending import may link to zero or one main scholarship; several imported records may link to the same scholarship. |

## 4. Complete data dictionary

The “Type” column reproduces the audit’s type notation. NULL = Yes permits SQL NULL; NULL = No means NOT NULL, not necessarily a required user-input field. PK = primary key; FK = foreign key; UQ = unique non-primary-key column; auto-increment is included in the type where reported. Types may be displayed using equivalent MySQL syntax, e.g. DECIMAL instead of NUMERIC, provided precision and scale are preserved.

### Entity 1: USER
Account identity, authentication, permissions and reset-token state.

| Column | Type | NULL | Key / reference | Description |
|---|---|---|---|---|
| user_id | integer AUTO_INCREMENT | No | PK | Unique account identifier. |
| last_login | datetime(6) | Yes | — | Most recent login timestamp, if recorded. |
| is_superuser | bool | No | — | Django superuser permission flag. |
| name | varchar(100) | No | — | Registered full name. |
| email | varchar(150) | No | UQ | Unique login email address. |
| password_hash | varchar(255) | No | — | Stored password hash (Django field password); never plaintext. |
| role | varchar(20) | No | — | Account role: Student or Admin. |
| reset_token | varchar(255) | Yes | — | Hash of the temporary password reset token, if present. |
| token_used | bool | No | — | Whether the reset credential has been used or invalidated. |
| token_expiry | datetime(6) | Yes | — | Password reset token expiration time. |
| is_active | bool | No | — | Whether the account is enabled. |
| is_staff | bool | No | — | Whether the account is marked as Django staff. |

**Implementation note:** password is the Django attribute; password_hash is the actual database column. last_login and is_superuser originate from Django base classes. The role/staff/superuser flags have different meanings. Django’s separate permission-related tables are not included here.

### Entity 2: STUDENT_PROFILE
Personal, academic and financial eligibility information for a student.

| Column | Type | NULL | Key / reference | Description |
|---|---|---|---|---|
| student_id | integer AUTO_INCREMENT | No | PK | Unique profile identifier. |
| user_id | integer | No | UQ; FK → USER.user_id | Account owning this profile; one profile at most per user. |
| dob | date | No | — | Date of birth. |
| course | varchar(100) | No | — | Current course. |
| specialization | varchar(100) | Yes | — | Optional academic specialization. |
| category | varchar(50) | No | — | Student eligibility category. |
| family_income | numeric(12, 2) | No | — | Annual family income in rupees. |
| domicile_state | varchar(100) | No | — | Student domicile state. |
| academic_score | numeric(5, 2) | No | — | Academic percentage. |

### Entity 3: SCHOLARSHIP
Main scholarship catalogue with requirements, amount and deadline.

| Column | Type | NULL | Key / reference | Description |
|---|---|---|---|---|
| scholarship_id | integer AUTO_INCREMENT | No | PK | Unique scholarship identifier. |
| scholarship_name | varchar(200) | No | — | Official scholarship title. |
| provider_name | varchar(150) | No | — | Organization offering the scholarship. |
| description | longtext | Yes | — | Scholarship description. |
| applicable_category | varchar(100) | No | — | Eligible category or category list. |
| scholarship_status | varchar(30) | No | — | Availability status, such as Active. |
| amount | numeric(12, 2) | Yes | — | Listed financial benefit in rupees, if recorded. |
| official_app_url | varchar(500) | Yes | — | Official application link, if recorded. |
| deadline | date | No | — | Application deadline. |
| academic_requirement | longtext | Yes | — | Text describing academic eligibility. |
| income_limit | numeric(12, 2) | Yes | — | Maximum annual family income, if specified. |
| eligible_course | varchar(200) | Yes | — | Eligible courses, if specified. |
| created_at | datetime(6) | No | — | Record creation time. |
| updated_at | datetime(6) | No | — | Last record update time. |

### Entity 4: SCHOLARSHIP_VERIFICATION
Verification history recorded by an admin account. Current public status uses the latest verification record.

| Column | Type | NULL | Key / reference | Description |
|---|---|---|---|---|
| verification_id | integer AUTO_INCREMENT | No | PK | Unique verification history identifier. |
| scholarship_id | integer | No | FK → SCHOLARSHIP.scholarship_id | Scholarship being reviewed. |
| user_id | integer | No | FK → USER.user_id | Account recording the verification decision. |
| verification_status | varchar(20) | No | — | Pending, Verified or Rejected. |
| source_url | varchar(500) | Yes | — | Supporting source URL, if present. |
| verified_at | datetime(6) | Yes | — | Time of verification, where applicable. |
| remarks | longtext | Yes | — | Review remarks or rejection reason. |
| created_at | datetime(6) | No | — | Record creation time. |
| updated_at | datetime(6) | No | — | Last record update time. |

### Entity 5: RECOMMENDATION
Stored matching results and saved-scholarship state.

| Column | Type | NULL | Key / reference | Description |
|---|---|---|---|---|
| recommend_id | integer AUTO_INCREMENT | No | PK | Unique recommendation record identifier. |
| student_id | integer | No | FK → STUDENT_PROFILE.student_id | Student receiving or saving the recommendation. |
| scholarship_id | integer | No | FK → SCHOLARSHIP.scholarship_id | Associated scholarship. |
| match_score | numeric(5, 2) | Yes | — | Computed match percentage, if available. |
| recommended_at | datetime(6) | No | — | Recorded recommendation timestamp. |
| ranking | integer | Yes | — | Recommendation rank, if available. |
| recommend_status | varchar(30) | No | — | Stored recommendation or bookmark status. |
| explaination | longtext | Yes | — | Explanation of the match; actual database column spelling. |

**Composite constraint:** unique_student_scholarship_rec on (student_id, scholarship_id), from the supplied applied migration. Keep the current column spelling explaination unless a deliberate rename migration is made.

### Entity 6: ELIGIBILITY_ANALYSIS
Persisted per-criterion eligibility analysis; baseline checks are evaluated dynamically.

| Column | Type | NULL | Key / reference | Description |
|---|---|---|---|---|
| check_id | integer AUTO_INCREMENT | No | PK | Unique stored analysis record identifier. |
| student_id | integer | No | FK → STUDENT_PROFILE.student_id | Student being evaluated. |
| scholarship_id | integer | No | FK → SCHOLARSHIP.scholarship_id | Scholarship being evaluated. |
| criteria_id | integer | No | FK → ELIGIBILITY_CRITERIA.criteria_id | Mandatory foreign key to the individual criterion. |
| actual_value | varchar(255) | Yes | — | Student value evaluated, if available. |
| expected_value | varchar(255) | Yes | — | Expected criterion value, if available. |
| explanation | longtext | Yes | — | Reason for the result. |
| result_status | varchar(30) | No | — | Individual criterion result. |
| overall_status | varchar(30) | No | — | Overall eligibility outcome. |
| created_at | datetime(6) | No | — | Analysis record creation time. |

**Implementation note:** criteria_id is NOT NULL. The current stored analysis records refer to additional eligibility criteria; baseline checks are evaluated by the eligibility engine.

### Entity 7: DEADLINE_REMINDER
Deadline-based notification schedule and sending status for saved scholarships.

| Column | Type | NULL | Key / reference | Description |
|---|---|---|---|---|
| reminder_id | integer AUTO_INCREMENT | No | PK | Unique deadline reminder identifier. |
| student_id | integer | No | FK → STUDENT_PROFILE.student_id | Student receiving the reminder. |
| scholarship_id | integer | No | FK → SCHOLARSHIP.scholarship_id | Saved scholarship with an application deadline. |
| reminder_days_before | integer | No | — | Reminder interval: 7 or 2 days in current application logic. |
| reminder_status | varchar(30) | No | — | Reminder lifecycle or participation status. |
| created_at | datetime(6) | No | — | Record creation time. |
| message | longtext | Yes | — | Notification text, if stored. |
| status | varchar(30) | No | — | Delivery-processing status such as Pending, Sent, Failed, Cancelled or Expired. |
| sent_at | datetime(6) | Yes | — | Recorded email sending timestamp, if sent. |
| scheduled_at | datetime(6) | No | — | Scheduled reminder delivery timestamp. |

**Application policy:** reminders are scheduled relative to the application deadline for saved scholarships, at the 7-day and 2-day intervals according to the current services. The audit does not establish a database-level unique reminder constraint. “Sent” records successful sending as recorded by the application, not confirmed delivery to an inbox.

### Entity 8: ELIGIBILITY_CRITERIA
Additional scholarship-specific eligibility rules.

| Column | Type | NULL | Key / reference | Description |
|---|---|---|---|---|
| criteria_id | integer AUTO_INCREMENT | No | PK | Unique individual criterion identifier. |
| scholarship_id | integer | No | FK → SCHOLARSHIP.scholarship_id | Scholarship to which the criterion applies. |
| criteria_name | varchar(150) | No | — | Human-readable criterion title. |
| criteria_type | varchar(50) | No | — | Criterion type, for example state, course or manual. |
| comparison_operator | varchar(10) | No | — | Rule comparison operator. |
| is_mandatory | bool | No | — | Whether the rule must be satisfied. |
| course | varchar(150) | Yes | — | Expected course, if applicable. |
| state | varchar(100) | Yes | — | Expected domicile state, if applicable. |

### Entity 9: REQUIRED_DOCUMENT
List of documents required by a scholarship; not uploaded student files.

| Column | Type | NULL | Key / reference | Description |
|---|---|---|---|---|
| required_doc_id | integer AUTO_INCREMENT | No | PK | Unique required-document record identifier. |
| scholarship_id | integer | No | FK → SCHOLARSHIP.scholarship_id | Scholarship requiring this document. |
| document_name | varchar(150) | No | — | Name of required document. |
| description | longtext | Yes | — | Optional description or requirement. |
| is_mandatory | bool | No | — | Whether the document is required. |

### Entity 10: PASSWORD_RESET_OTP
Supporting authentication entity for hashed password-reset OTPs, expiry and rate-limiting state.

| Column | Type | NULL | Key / reference | Description |
|---|---|---|---|---|
| id | bigint AUTO_INCREMENT | No | PK | Unique OTP record identifier. |
| user_id | integer | No | UQ; FK → USER.user_id | Account associated with the OTP record; unique. |
| otp_hash | varchar(128) | No | — | Secure OTP hash; not the six-digit plaintext OTP. |
| otp_expiry | datetime(6) | Yes | — | OTP expiration timestamp. |
| is_used | bool | No | — | Whether OTP has been used or invalidated. |
| failed_attempts | smallint UNSIGNED | No | — | Failed OTP verification attempts in the attempt window. |
| attempt_window_started_at | datetime(6) | Yes | — | Start of the verification-attempt window. |
| last_sent_at | datetime(6) | Yes | — | Timestamp of the most recent OTP send request recorded. |
| send_count | smallint UNSIGNED | No | — | Recorded OTP sends within the send window. |
| send_window_started_at | datetime(6) | Yes | — | Start of the OTP send-rate window. |
| created_at | datetime(6) | No | — | OTP record creation time. |
| updated_at | datetime(6) | No | — | Most recent OTP record update time. |

**Application policy:** the current services use a 5-minute OTP, 10-minute separate reset token, 60-second resend cooldown, 5 sends per hour and a maximum of 5 OTP attempts per attempt window. These are service rules, not SQL constraints.

### Entity 11: PENDING_SCHOLARSHIP
Supporting import staging and administrative review entity.

| Column | Type | NULL | Key / reference | Description |
|---|---|---|---|---|
| pending_id | integer AUTO_INCREMENT | No | PK | Unique imported scholarship record identifier. |
| source_name | varchar(200) | No | — | Name of the source website. |
| source_url | varchar(500) | No | — | URL of the collected source. |
| scholarship_name | varchar(200) | No | — | Collected scholarship name. |
| provider_name | varchar(150) | No | — | Collected provider name. |
| description | longtext | Yes | — | Collected or corrected description. |
| applicable_category | varchar(100) | No | — | Collected or corrected eligibility category. |
| scholarship_status | varchar(30) | No | — | Collected or corrected availability status. |
| amount | numeric(12, 2) | Yes | — | Listed financial benefit, if collected. |
| official_app_url | varchar(500) | Yes | — | Official application URL, if available. |
| deadline | date | Yes | — | Collected or corrected deadline; may be missing before approval. |
| academic_requirement | longtext | Yes | — | Collected academic eligibility requirement. |
| income_limit | numeric(12, 2) | Yes | — | Collected maximum income limit, if specified. |
| eligible_course | varchar(200) | Yes | — | Collected eligible course, if specified. |
| raw_data | json | No | — | Original collected data preserved for review in JSON form. |
| review_status | varchar(20) | No | — | Pending, Approved or Rejected. |
| reviewed_by_id | integer | Yes | FK → USER.user_id | Optional reviewer account. |
| approved_scholarship_id | integer | Yes | FK → SCHOLARSHIP.scholarship_id | Optional reference to the resulting or reused main scholarship. |
| collected_at | datetime(6) | No | — | Collection timestamp. |
| reviewed_at | datetime(6) | Yes | — | Review timestamp, if reviewed. |

**Implementation note:** reviewer and approved-scholarship references are nullable. Approval does not automatically mark a scholarship Verified. A record may reuse an existing scholarship of the same name and provider. The model audit does not establish a database-level unique name/provider constraint.

## 5. Exact updates to make in the original Miro board

1. Preserve all nine existing main entity names and numbers.
2. Add Entity 10: PASSWORD_RESET_OTP, with its 12 columns and a unique, non-null user_id FK to USER.
3. Add Entity 11: PENDING_SCHOLARSHIP, with its 20 columns and optional reviewed_by_id and approved_scholarship_id foreign keys.
4. Show USER to STUDENT_PROFILE as one-to-zero-or-one, not one-to-many.
5. Ensure ELIGIBILITY_ANALYSIS has three mandatory foreign keys: student_id, scholarship_id and criteria_id. Draw the additional ELIGIBILITY_CRITERIA to ELIGIBILITY_ANALYSIS relationship if it is missing.
6. Annotate RECOMMENDATION with the composite unique constraint on student_id + scholarship_id. This is separate from the primary key.
7. Use the actual column spelling explaination in RECOMMENDATION and explanation in ELIGIBILITY_ANALYSIS. Do not silently rename either in documentation.
8. Include all authentication flags and timestamp columns listed in USER, and both lifecycle/delivery status columns in DEADLINE_REMINDER.
9. Do not add separate application, dashboard, saved scholarship or report tables. They do not exist as custom tables in the supplied model inventory.
10. Use separate optional-one and mandatory-one cardinality markers for the nullable pending-import links versus the non-null relationships.

## 6. Final physical database verification

Run these read-only/check commands from the existing backend folder before submission:

```powershell
.\venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\venv\Scripts\python.exe manage.py migrate --check
```

For exact physical constraints, indexes, column defaults and SQL types in the configured MySQL database, use the following schema-only query (it prints table definitions, not student data or database credentials):

```powershell
.\venv\Scripts\python.exe manage.py shell -c "from django.apps import apps; from django.db import connection; names = [m._meta.db_table for m in apps.get_models() if m._meta.app_label in ['accounts','scholarships','recommendations','reminders','scholarship_importer']]; cursor = connection.cursor(); [(cursor.execute('SHOW CREATE TABLE ' + connection.ops.quote_name(name)), print(cursor.fetchone()[1])) for name in names]; cursor.close()"
```

Compare that output to the data dictionary. The schema audit snapshot is not a substitute for this current database verification. No database changes are proposed by this document.

## 7. December 26 architecture update (no new entities)

Recent password-change, admin permissions, visibility, notification monitoring and scaffold cleanup changes required no migrations. The 225-test post-cleanup run and `makemigrations --check --dry-run` were successful. `eligibility` remains a functional non-model Python package; the actual `EligibilityCriteria` model belongs to `scholarships` and `EligibilityAnalysis` belongs to `recommendations`. The three empty scaffolds `document`, `documents`, and `verification` were removed at commit `29e85aa`. RequiredDocument and ScholarshipVerification remain in `scholarships`. Admin notification monitoring reads `DEADLINE_REMINDER`, reports are computed from existing records, saved scholarships reuse `RECOMMENDATION`, and change password uses USER, PASSWORD_RESET_OTP and SimpleJWT's library-managed blacklist tables. Do not add duplicate model tables, a global reminder settings table, a scholarship application tracking table or a dashboard table merely to match static frontend cards. This dictionary supersedes the earlier nine-entity draft. The dataset commit b08f4d7 adds fixtures and restoration documentation, not new business entities. See [database setup](../../database/demo_data/DATABASE_SETUP.md). The 28 December snapshot was rechecked for 11 custom models and 117 local model fields; physical MySQL constraints remain a separate verification step.
