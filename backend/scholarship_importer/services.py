
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError

from .models import PendingScholarship
from scholarships.models import Scholarship


@transaction.atomic
def approve_pending_scholarship(pending_id, admin_user):

    pending = PendingScholarship.objects.select_for_update().get(
        pending_id=pending_id
    )

    if pending.review_status != PendingScholarship.ReviewStatus.PENDING:
        raise ValidationError(
            "Only Pending scholarships can be approved."
        )

    if not pending.applicable_category or not pending.applicable_category.strip():
        raise ValidationError(
            "Applicable category is required before approval."
        )

    if not pending.deadline:
        raise ValidationError(
            "Scholarship deadline is required before approval."
        )

    if not pending.scholarship_name.strip():
        raise ValidationError("Scholarship name is required.")

    if not pending.provider_name.strip():
        raise ValidationError("Provider name is required.")

    existing = Scholarship.objects.filter(
        scholarship_name__iexact=pending.scholarship_name.strip(),
        provider_name__iexact=pending.provider_name.strip()
    ).first()

    if existing:
        scholarship = existing
    else:
        scholarship = Scholarship.objects.create(
            scholarship_name=pending.scholarship_name.strip(),
            provider_name=pending.provider_name.strip(),
            description=pending.description,
            applicable_category=pending.applicable_category.strip(),
            scholarship_status=pending.scholarship_status,
            amount=pending.amount,
            official_app_url=pending.official_app_url,
            deadline=pending.deadline,
            academic_requirement=pending.academic_requirement,
            income_limit=pending.income_limit,
            eligible_course=pending.eligible_course
        )

    pending.review_status = PendingScholarship.ReviewStatus.APPROVED
    pending.reviewed_by = admin_user
    pending.reviewed_at = timezone.now()
    pending.approved_scholarship = scholarship

    pending.save(
        update_fields=[
            'review_status',
            'reviewed_by',
            'reviewed_at',
            'approved_scholarship'
        ]
    )

    return scholarship

@transaction.atomic
def reject_pending_scholarship(pending_id, admin_user):

    pending = PendingScholarship.objects.select_for_update().get(
        pending_id=pending_id
    )

    if pending.review_status != PendingScholarship.ReviewStatus.PENDING:
        raise ValidationError(
            "Only Pending scholarships can be rejected."
        )

    pending.review_status = PendingScholarship.ReviewStatus.REJECTED
    pending.reviewed_by = admin_user
    pending.reviewed_at = timezone.now()

    pending.save(
        update_fields=[
            'review_status',
            'reviewed_by',
            'reviewed_at'
        ]
    )

    return pending
