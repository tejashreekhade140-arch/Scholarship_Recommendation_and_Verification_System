import logging

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from accounts.models import StudentProfile
from recommendations.models import Recommendation
from scholarships.visibility import get_public_scholarships

from .models import DeadlineReminder
from .services import (
    calculate_scheduled_at,
    generate_reminder_message
)


logger = logging.getLogger(__name__)


@transaction.atomic
def process_reminder(reminder_id, student_id):

    student = StudentProfile.objects.select_for_update().filter(
        pk=student_id
    ).first()

    if student is None:
        return 'skipped'

    reminder = DeadlineReminder.objects.select_for_update().filter(
        pk=reminder_id,
        student=student,
        reminder_status='Active',
        status='Pending'
    ).first()

    if reminder is None:
        return 'skipped'

    scholarship = reminder.scholarship

    now = timezone.now()

    is_saved = Recommendation.objects.filter(
        student=student,
        scholarship=scholarship,
        recommend_status='Saved'
    ).exists()

    # Cancel reminders for unsaved scholarships,
    # inactive students or inactive scholarships.
    if (
        not is_saved
        or not student.user.is_active
        or scholarship.scholarship_status.strip().lower() != 'active'
    ):

        reminder.reminder_status = 'Cancelled'
        reminder.status = 'Cancelled'
        reminder.save()

        return 'cancelled'

    # Do not send reminders after the application deadline.
    if scholarship.deadline < timezone.localdate():

        reminder.reminder_status = 'Inactive'
        reminder.status = 'Expired'
        reminder.save()

        return 'expired'

    # Only verified scholarships can receive reminders.
    if not get_public_scholarships().filter(
        pk=scholarship.pk
    ).exists():

        reminder.reminder_status = 'Cancelled'
        reminder.status = 'Cancelled'
        reminder.save()

        return 'cancelled'

    # Recalculate the schedule if the deadline has changed.
    reminder.scheduled_at = calculate_scheduled_at(
        scholarship.deadline,
        reminder.reminder_days_before
    )

    reminder.message = generate_reminder_message(scholarship)

    # Avoid sending a missed 7-day reminder alongside
    # the 2-day reminder.
    two_day_schedule = calculate_scheduled_at(
        scholarship.deadline,
        2
    )

    if (
        reminder.reminder_days_before == 7
        and now >= two_day_schedule
    ):

        reminder.reminder_status = 'Cancelled'
        reminder.status = 'Cancelled'
        reminder.save()

        return 'cancelled'

    if reminder.scheduled_at > now:

        reminder.save(
            update_fields=['scheduled_at', 'message']
        )

        return 'not_due'

    try:

        sent_count = send_mail(
            subject='ScholarSpot - Scholarship Deadline Reminder',
            message=reminder.message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[student.user.email],
            fail_silently=False
        )

        if sent_count != 1:
            raise RuntimeError(
                'Email backend did not accept the reminder.'
            )

    except Exception:

        logger.warning(
            'Email delivery failed for reminder %s.',
            reminder.pk
        )

        reminder.status = 'Failed'
        reminder.save()

        return 'failed'

    reminder.status = 'Sent'
    reminder.reminder_status = 'Completed'
    reminder.sent_at = timezone.now()

    reminder.save()

    return 'sent'