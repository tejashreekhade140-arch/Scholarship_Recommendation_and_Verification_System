
from django.db import transaction

from scholarship_importer.models import PendingScholarship
from .nsp import extract_nsp_scholarship


def save_nsp_scholarships(cards):
    """
    Save NSP scholarships into PendingScholarship.

    Existing Scholarship records are never modified.
    Every imported record requires Admin approval.
    """

    saved_count = 0
    skipped_count = 0

    with transaction.atomic():

        for card in cards:

            data = extract_nsp_scholarship(card)

            if not data:
                skipped_count += 1
                continue

            scholarship_name = data["scholarship_name"].strip()
            provider_name = data.get("provider_name") or "Unknown Provider"

            # Check existing public scholarships
            already_exists = PendingScholarship.objects.filter(
                scholarship_name__iexact=scholarship_name,
                provider_name__iexact=provider_name
            ).exists()

            if already_exists:
                skipped_count += 1
                continue

            from scholarships.models import Scholarship

            public_exists = Scholarship.objects.filter(
                scholarship_name__iexact=scholarship_name,
                provider_name__iexact=provider_name
            ).exists()

            if public_exists:
                skipped_count += 1
                continue

            documents = {
                "document_links": data["document_links"],
                "specifications_url": data["specifications_url"],
                "faq_url": data["faq_url"],
                "has_documents": data["has_documents"],
            }

            PendingScholarship.objects.create(
                source_name=data["source_name"],
                source_url=data["source_url"],
                scholarship_name=scholarship_name,
                provider_name=provider_name,
                deadline=data["deadline"],
                raw_data=documents,
                review_status=PendingScholarship.ReviewStatus.PENDING
            )

            saved_count += 1

    return {
        "saved": saved_count,
        "skipped": skipped_count,
        "total": saved_count + skipped_count
    }
