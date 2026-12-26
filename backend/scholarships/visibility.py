from django.db.models import OuterRef, Subquery
from django.utils import timezone

from accounts.permissions import is_scholarspot_admin

from .models import Scholarship, ScholarshipVerification


def is_scholarship_admin(user):

    return is_scholarspot_admin(user)


def get_public_scholarships():

    latest_verification = (
        ScholarshipVerification.objects.filter(
            scholarship_id=OuterRef('pk')
        ).order_by(
            '-created_at',
            '-pk'
        ).values(
            'verification_status'
        )[:1]
    )

    return Scholarship.objects.annotate(
        latest_verification_status=Subquery(
            latest_verification
        )
    ).filter(
        scholarship_status__iexact='Active',
        deadline__gte=timezone.localdate(),
        latest_verification_status='Verified'
    )


def get_visible_scholarships(user):

    if is_scholarship_admin(user):

        return Scholarship.objects.all()

    return get_public_scholarships()