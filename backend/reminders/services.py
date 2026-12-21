from datetime import datetime, time, timedelta

from django.db import transaction
from django.utils import timezone

from rest_framework.exceptions import ValidationError

from accounts.models import StudentProfile
from scholarships.models import Scholarship
from recommendations.models import Recommendation

from .models import DeadlineReminder


REMINDER_DAYS = [7, 2]


def calculate_scheduled_at(deadline, days_before):

    reminder_date = deadline - timedelta(days=days_before)

    return timezone.make_aware(
        datetime.combine(reminder_date, time(9, 0)),
        timezone.get_default_timezone()
    )


def generate_reminder_message(scholarship):

    return (
        f"Hello Student,\n\n"
        f"This is a reminder for your saved scholarship.\n\n"
        f"Scholarship: {scholarship.scholarship_name}\n"
        f"Provider: {scholarship.provider_name}\n"
        f"Application Deadline: "
        f"{scholarship.deadline.strftime('%d %B %Y')}\n\n"
        f"Please complete your application before the deadline.\n\n"
        f"Regards,\nScholarSpot Team"
    )


@transaction.atomic
def schedule_deadline_reminders(student, scholarship):

    student = StudentProfile.objects.select_for_update().get(
        pk=student.pk
    )

    scholarship = Scholarship.objects.get(
        pk=scholarship.pk
    )

    is_saved = Recommendation.objects.filter(
        student=student,
        scholarship=scholarship,
        recommend_status='Saved'
    ).exists()

    if not is_saved:
        raise ValidationError(
            'Reminders are available only for saved scholarships.'
        )

    if scholarship.scholarship_status.strip().lower() != 'active':
        raise ValidationError(
            'This scholarship is not active.'
        )

    if scholarship.deadline < timezone.localdate():
        raise ValidationError(
            'The scholarship deadline has passed.'
        )

    latest_verification = scholarship.verifications.order_by(
        '-created_at', '-pk'
    ).first()

    if (
        latest_verification
        and latest_verification.verification_status == 'Rejected'
    ):
        raise ValidationError(
            'This scholarship has been rejected.'
        )

    now = timezone.now()

    reminders = []

    for days_before in REMINDER_DAYS:

        scheduled_at = calculate_scheduled_at(
            scholarship.deadline,
            days_before
        )

        # Do not create a missed 7-day reminder.
        if days_before == 7 and scheduled_at <= now:
            continue

        # The 2-day reminder remains due immediately
        # if its scheduled date has already passed.

        reminder = DeadlineReminder.objects.select_for_update().filter(
            student=student,
            scholarship=scholarship,
            reminder_days_before=days_before
        ).first()

        if reminder is None:

            reminder = DeadlineReminder.objects.create(
                student=student,
                scholarship=scholarship,
                reminder_days_before=days_before,
                scheduled_at=scheduled_at,
                message=generate_reminder_message(scholarship),
                reminder_status='Active',
                status='Pending'
            )

        elif not (
            reminder.scheduled_at == scheduled_at
            and (
                reminder.status == 'Sent'
                or (
                    reminder.status == 'Pending'
                    and reminder.reminder_status == 'Active'
                )
            )
        ):

            reminder.scheduled_at = scheduled_at
            reminder.message = generate_reminder_message(scholarship)
            reminder.reminder_status = 'Active'
            reminder.status = 'Pending'
            reminder.sent_at = None

            reminder.save()

        reminders.append(reminder)

    return reminders


def cancel_deadline_reminders(student, scholarship):

    return DeadlineReminder.objects.filter(
        student=student,
        scholarship=scholarship,
        status__in=['Pending', 'Failed'],
        reminder_status='Active'
    ).update(
        reminder_status='Cancelled',
        status='Cancelled'
    )