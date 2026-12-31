"""Restore source metadata into a NEW, local ScholarSpot demo database.

Run through Django's manage.py shell after loading the public fixture.
This restores Pending verification records only. It never republishes data.
"""
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

from django.db import connection, transaction
from accounts.models import User
from accounts.permissions import is_scholarspot_admin
from scholarships.models import Scholarship, ScholarshipVerification

ALLOWED_DATABASES = {"scholarspot_submission", "scholarspot_restorecheck"}
ALLOWED_SOURCE_HOSTS = {"scholarships.gov.in", "www.vidyasaarathi.co.in"}


def check_database():
    if connection.vendor != "mysql":
        raise RuntimeError("This helper is intended for a local MySQL demo database.")
    with connection.cursor() as cursor:
        cursor.execute("SELECT DATABASE()")
        actual = cursor.fetchone()[0]
    if actual not in ALLOWED_DATABASES:
        raise RuntimeError(f"Refusing to write to database {actual!r}. Use a fresh submission or restore-check database.")
    expected = os.environ.get("DB_NAME")
    if actual != expected:
        raise RuntimeError("Actual database does not match DB_NAME. No records changed.")
    return actual


def restore_metadata(path, admin):
    if not is_scholarspot_admin(admin):
        raise RuntimeError("A local active staff Admin account is required.")
    records = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(records, list) or not records:
        raise ValueError("Expected a nonempty verification metadata list.")

    ids = set()
    for row in records:
        pk = row["scholarship_id"]
        if type(pk) is not int or pk <= 0 or pk in ids:
            raise ValueError("Invalid or duplicate scholarship ID in the metadata.")
        ids.add(pk)
        if row["verification_status"] not in {"Pending", "Verified", "Rejected"}:
            raise ValueError("Unexpected historical verification status.")
        url = row.get("source_url") or ""
        parsed = urlsplit(url)
        if parsed.scheme != "https" or parsed.hostname not in ALLOWED_SOURCE_HOSTS:
            raise ValueError(f"Scholarship {pk} needs a trusted official source URL review.")

    created = 0
    with transaction.atomic():
        scholarships = Scholarship.objects.select_for_update().in_bulk(ids)
        if set(scholarships) != ids:
            raise ValueError("Metadata IDs do not match loaded scholarships. Load the matching fixture first.")
        for row in records:
            scholarship = scholarships[row["scholarship_id"]]
            # Do not overwrite a review already carried out on this restored database.
            if ScholarshipVerification.objects.filter(scholarship=scholarship).exists():
                continue
            ScholarshipVerification.objects.create(
                scholarship=scholarship,
                user=admin,
                verification_status=ScholarshipVerification.VerificationStatus.PENDING,
                source_url=row["source_url"],
                verified_at=None,
                remarks=(
                    "Restored source metadata. Historical status: "
                    + row["verification_status"]
                    + ". Current admin review required before publication."
                ),
            )
            created += 1
    return created, len(records) - created


def main():
    actual = check_database()
    email = os.environ.get("SCHOLARSPOT_RESTORE_ADMIN_EMAIL", "").strip()
    if not email:
        raise RuntimeError("Set SCHOLARSPOT_RESTORE_ADMIN_EMAIL to your new local admin email.")
    admin = User.objects.get(email__iexact=email)
    path = Path(__file__).resolve().parent / "scholarspot_verification_metadata.json"
    created, skipped = restore_metadata(path, admin)
    print("Database:", actual)
    print("Created Pending verification records:", created)
    print("Existing records left unchanged:", skipped)
    print("Total verification records:", ScholarshipVerification.objects.count())


if __name__ == "__main__":
    main()
