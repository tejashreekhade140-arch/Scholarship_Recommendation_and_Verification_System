# ScholarSpot — Database Setup and Demo Dataset

Project: Scholarship Recommendation and Eligibility Verification System
Backend: Django REST Framework + MySQL
Dataset snapshot: 31 December 2026

## 1. What is included

| File | Purpose |
|---|---|
| scholarspot_public_scholarships.json | Django UTF-8 fixture: 18 scholarships, 93 eligibility criteria and 99 required-document entries (210 objects) |
| scholarspot_verification_metadata.json | 18 source/verification metadata entries: 14 historically Pending, 4 historically Verified |
| restore_verification_metadata.py | Restores official source metadata as new Pending reviews linked to a locally created admin |
| DATABASE_SETUP.md | This guide |

The dataset is based on official government scholarship information. Amounts, category coverage and special eligibility rules that require manual confirmation are not treated as guaranteed eligibility.

This dataset does **not** contain user accounts, password hashes, student profiles, OTPs, JWTs, recommendations, saved scholarships, reminder records or the importer's original staging records. A complete private SQL backup is separate and must not be shared or committed.

## 2. Requirements

- Python compatible with the project's pinned requirements.
- MySQL Server and a local account with privileges on a new database.
- The integrated ScholarSpot repository and its backend requirements.
- The four files above placed in `database/demo_data/`.

Use a separate database for each installation. Do **not** restore the fixture onto an existing project database: fixture primary keys can overwrite existing data.

## 3. Create a new local database

In MySQL Workbench, using your own local database administrator account:

```sql
CREATE DATABASE scholarspot_submission
CHARACTER SET utf8mb4;
```

Grant privileges on this new schema to your own dedicated local application user. For example, if that user is already created:

```sql
GRANT ALL PRIVILEGES ON scholarspot_submission.*
TO 'scholarspot_user'@'localhost';
```

Use your actual local account name. Do not hardcode or share database passwords. If the schema already exists, inspect it first; do not overwrite it.

## 4. Configure Django locally

From the repository's `backend` directory, create the environment if one is not already present, then install dependencies:

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

Create a private `.env` based on the project's configuration or `.env.example`. Set a unique local Django secret key and your own MySQL user, password, hostname and port. Retain console email delivery for a safe local demo unless authorized email delivery is deliberately configured. Keep secrets out of Git.

Use a new PowerShell terminal for this installation:

```powershell
$env:DB_NAME = "scholarspot_submission"
```

Confirm the actual database connection before making changes:

```powershell
.\venv\Scripts\python.exe manage.py shell -c "from django.db import connection; c=connection.cursor(); c.execute('SELECT DATABASE()'); print(c.fetchone()); c.close()"
```

Expected: `('scholarspot_submission',)`.

## 5. Apply migrations and load the dataset

```powershell
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py shell -c "from scholarships.models import Scholarship, EligibilityCriteria, RequiredDocument; print(Scholarship.objects.count(), EligibilityCriteria.objects.count(), RequiredDocument.objects.count())"
```

Confirm all three counts are zero. Load the fixture only once into the empty database:

```powershell
.\venv\Scripts\python.exe manage.py loaddata "../database/demo_data/scholarspot_public_scholarships.json"
```

Expected: `Installed 175 object(s) from 1 fixture(s)`.

Confirm the records:

```powershell
.\venv\Scripts\python.exe manage.py shell -c "from scholarships.models import Scholarship, EligibilityCriteria, RequiredDocument; print('Scholarships:',Scholarship.objects.count()); print('Criteria:',EligibilityCriteria.objects.count()); print('Documents:',RequiredDocument.objects.count())"
```

Expected: 18, 93 and 99.

If Windows exports a fixture that cannot be loaded due to encoding, regenerate it with Python's UTF-8 mode in the authorized source database (not the empty target):

```powershell
.\venv\Scripts\python.exe -X utf8 manage.py dumpdata scholarships.Scholarship scholarships.EligibilityCriteria scholarships.RequiredDocument --indent 2 --output "scholarspot_public_scholarships.json"
```

The distributed fixture should already be valid UTF-8.

## 6. Create your own local demo administrator

```powershell
.\venv\Scripts\python.exe manage.py createsuperuser
```

Use your own email, display name and strong private password. The custom user model uses email authentication. Never reuse or share the original integration credentials.

Restore source metadata using the email you just created:

```powershell
$env:SCHOLARSPOT_RESTORE_ADMIN_EMAIL = "your-local-admin-email@example.com"
.\venv\Scripts\python.exe manage.py shell -c "import runpy; runpy.run_path('../database/demo_data/restore_verification_metadata.py', run_name='__main__')"
```

Replace the example email with your actual newly created administrator email.

Expected for a fresh restore: 18 new Pending verification records. The helper allows only the `scholarspot_submission` and `scholarspot_restorecheck` schemas, and it leaves existing verification records unchanged on repeated execution.

### Publication rules

Historical statuses and source URLs are audit metadata, not fresh administrative approval. The helper does not copy the previous reviewer or verification timestamp and does not automatically mark any record Verified.

Use Django Admin to review the actual source and current rules for each record. Only publish a scholarship after confirming it is currently active and its official application deadline has not passed. The snapshot's national schemes listed 31 December 2026; the Maharashtra PM YASASVI post-matric listing had a 31 January 2027 deadline. Recheck the official portal on the actual demonstration date. Never change deadlines just to populate the UI.

## 7. Start and test the local backend

```powershell
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

- API health: http://127.0.0.1:8000/
- Django Admin: http://127.0.0.1:8000/admin/
- Public scholarships: http://127.0.0.1:8000/api/scholarships/

This development server is for local testing, not production deployment. Public scholarship responses can be empty before review or after deadlines pass. Leave authentication and visibility restrictions intact.

Use a locally registered test student. Create their student profile before testing recommendations, eligibility, saved scholarships or reminders. Configure the frontend with its local backend URL and existing documented CORS origins.

## 8. Results and limitations

On the developer's Windows/MySQL environment, loading the public fixture into a distinct restore-check database reproduced the 16 scholarship, 80 criteria and 79 document counts. The source-metadata restoration process intentionally retains Pending status. The new helper was tested against the copied Django models in an isolated test database: it rejects a non-MySQL target, preserves Pending status, leaves existing reviews unchanged on repeat runs and rejects mismatched IDs. The metadata insertion logic was tested separately from the MySQL guard. On 31 December 2026, the updated fixture and metadata helper were successfully restored into the separate scholarspot_submission MySQL database: 18 scholarships, 93 eligibility criteria, 99 documents and 18 Pending verification records. Repeated execution created zero duplicate records. No scholarships were automatically published. The trusted HTTPS sources include scholarships.gov.in and www.vidyasaarathi.co.in.

This is a sanitized setup, not a complete restoration of the live database. For full disaster recovery, use the private MySQL dump on an authorized isolated system and verify the restore separately.

## 9. Submission checklist

- [ ] Review the JSON files and confirm they contain only public scholarship records and source metadata.
- [ ] Exclude `.env`, database passwords, authentication tokens, private SQL files, virtual environments and node_modules from Git.
- [ ] Re-run the fixture restoration in a fresh database when evaluating setup.
- [ ] Review current scholarship eligibility, source links and deadlines.
- [ ] Test student registration, profile creation/update, recommendations, eligibility, scholarship saving, reminders and authorized administrative APIs.
- [ ] Complete frontend/backend integration testing before merging to the final branch.
