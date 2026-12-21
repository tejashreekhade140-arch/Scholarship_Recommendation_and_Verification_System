from decimal import Decimal, ROUND_HALF_UP

from django.utils import timezone
from django.db import transaction

from accounts.models import StudentProfile
from scholarships.models import Scholarship
from eligibility.services import evaluate_eligibility

from .models import Recommendation


def calculate_match_score(checks):

    if not checks:
        return Decimal('0.00')

    passed = sum(
        1 for check in checks
        if check['result'] == 'pass'
    )

    score = Decimal(passed) * 100 / Decimal(len(checks))

    return score.quantize(
        Decimal('0.01'),
        rounding=ROUND_HALF_UP
    )


def generate_recommendations(student):

    saved_ids = set(
        Recommendation.objects.filter(
            student=student,
            recommend_status='Saved'
        ).values_list('scholarship_id', flat=True)
    )

    scholarships = Scholarship.objects.filter(
        scholarship_status__iexact='Active',
        deadline__gte=timezone.localdate()
    ).prefetch_related('criteria', 'verifications')

    recommendations = []
    needs_review = []

    for scholarship in scholarships:

        result = evaluate_eligibility(student, scholarship)

        if result['status'] == 'not_eligible':
            continue

        latest_verification = max(
            scholarship.verifications.all(),
            key=lambda item: (item.created_at, item.pk),
            default=None
        )

        verification_status = (
            latest_verification.verification_status
            if latest_verification
            else 'Unverified'
        )

        if verification_status == 'Rejected':
            continue

        item = {
            'scholarship_id': scholarship.scholarship_id,
            'scholarship_name': scholarship.scholarship_name,
            'provider_name': scholarship.provider_name,
            'amount': scholarship.amount,
            'deadline': scholarship.deadline,
            'eligibility_status': result['status'],
            'verification_status': verification_status,
            'match_score': calculate_match_score(
                result['checks']
            ),
            'checks': result['checks'],
            'is_saved': scholarship.pk in saved_ids
        }

        if result['status'] == 'eligible':
            recommendations.append(item)

        else:
            needs_review.append(item)

    recommendations.sort(
        key=lambda item: (
            item['verification_status'] != 'Verified',
            -item['match_score'],
            item['amount'] is None,
            -(item['amount'] or Decimal('0')),
            item['deadline'],
            item['scholarship_id']
        )
    )

    for rank, item in enumerate(recommendations, start=1):
        item['ranking'] = rank

    return {
        'total_recommendations': len(recommendations),
        'recommendations': recommendations,
        'needs_review': needs_review
    }


@transaction.atomic
def save_recommendations(student):

    student = StudentProfile.objects.select_for_update().get(
        pk=student.pk
    )

    result = generate_recommendations(student)

    current_ids = []

    groups = [
        (result['recommendations'], 'Recommended'),
        (result['needs_review'], 'Needs Review')
    ]

    for items, recommendation_status in groups:

        for item in items:

            explanation = ' '.join(
                check['reason']
                for check in item['checks']
            )

            explanation += (
                f" Verification status: "
                f"{item['verification_status']}."
            )

            final_status = (
                'Saved'
                if item['is_saved']
                else recommendation_status
            )

            record, created = Recommendation.objects.update_or_create(
                student=student,
                scholarship_id=item['scholarship_id'],
                defaults={
                    'match_score': item['match_score'],
                    'ranking': item.get('ranking'),
                    'recommend_status': final_status,
                    'explaination': explanation,
                    'recommended_at': timezone.now()
                }
            )

            current_ids.append(item['scholarship_id'])

            item['recommend_id'] = record.recommend_id

    # Identify outdated recommendations
    outdated = Recommendation.objects.filter(
        student=student
    ).exclude(
        scholarship_id__in=current_ids
    )

    # Preserve manually saved scholarships
    outdated.filter(
        recommend_status='Saved'
    ).update(
        ranking=None,
        match_score=None,
        explaination='No longer matches current eligibility requirements.'
    )

    # Deactivate other outdated recommendations
    outdated.exclude(
        recommend_status='Saved'
    ).update(
        recommend_status='Not Recommended',
        ranking=None,
        match_score=None,
        explaination='No longer matches current eligibility requirements.'
    )

    return result