from django.db import transaction

from accounts.models import StudentProfile

from reminders.services import (
    schedule_deadline_reminders,
    cancel_deadline_reminders
)

from .models import Recommendation
from .services import generate_recommendations


@transaction.atomic
def save_scholarship(student, scholarship):

    student = StudentProfile.objects.select_for_update().get(
        pk=student.pk
    )

    record, created = Recommendation.objects.get_or_create(
        student=student,
        scholarship=scholarship,
        defaults={
            'recommend_status': 'Saved'
        }
    )

    if record.recommend_status != 'Saved':

        record.recommend_status = 'Saved'
        record.save(update_fields=['recommend_status'])

    reminders = schedule_deadline_reminders(
        student,
        scholarship
    )

    return record, reminders


@transaction.atomic
def unsave_scholarship(student, scholarship):

    student = StudentProfile.objects.select_for_update().get(
        pk=student.pk
    )

    record = Recommendation.objects.filter(
        student=student,
        scholarship=scholarship,
        recommend_status='Saved'
    ).first()

    if record is not None:

        result = generate_recommendations(student)

        record.recommend_status = 'Not Recommended'
        record.match_score = None
        record.ranking = None

        groups = [
            (result['recommendations'], 'Recommended'),
            (result['needs_review'], 'Needs Review')
        ]

        for items, recommendation_status in groups:

            for item in items:

                if item['scholarship_id'] == scholarship.pk:

                    record.recommend_status = recommendation_status
                    record.match_score = item['match_score']
                    record.ranking = item.get('ranking')

                    break

        record.save()

    cancelled_count = cancel_deadline_reminders(
        student,
        scholarship
    )

    return cancelled_count