from django.db import transaction

from accounts.models import StudentProfile
from recommendations.models import EligibilityAnalysis
from scholarships.models import Scholarship

from .services import evaluate_eligibility


@transaction.atomic
def save_eligibility_analysis(student, scholarship):

    student = StudentProfile.objects.select_for_update().get(
        pk=student.pk
    )

    scholarship = Scholarship.objects.prefetch_related(
        'criteria'
    ).get(pk=scholarship.pk)

    result = evaluate_eligibility(student, scholarship)

    records = []

    for check in result['checks']:

        criteria_id = check.get('criteria_id')

        if criteria_id is None:
            continue

        records.append(
            EligibilityAnalysis(
                student=student,
                scholarship=scholarship,
                criteria_id=criteria_id,
                actual_value=check.get('actual_value'),
                expected_value=check.get('expected_value'),
                explanation=check['reason'],
                result_status=check['result'],
                overall_status=result['status']
            )
        )

    # Replace the previous saved analysis
    EligibilityAnalysis.objects.filter(
        student=student,
        scholarship=scholarship
    ).delete()

    EligibilityAnalysis.objects.bulk_create(records)

    return {
        **result,
        'saved_checks': len(records)
    }