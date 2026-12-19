import re
from decimal import Decimal

from django.utils import timezone


def normalize(value):
    return " ".join(str(value or "").strip().lower().split())


def evaluate_eligibility(student, scholarship):

    checks = []

    def add_check(rule, result, reason, mandatory=True):
        checks.append({
            'rule': rule,
            'result': result,
            'reason': reason,
            'mandatory': mandatory
        })

    # 1. Scholarship status
    if normalize(scholarship.scholarship_status) == 'active':
        add_check('status', 'pass', 'Scholarship is active.')
    else:
        add_check('status', 'fail', 'Scholarship is not active.')

    # 2. Application deadline
    if scholarship.deadline >= timezone.localdate():
        add_check('deadline', 'pass', 'Application deadline is valid.')
    else:
        add_check('deadline', 'fail', 'Application deadline has passed.')

    # 3. Category
    categories = [
        normalize(category)
        for category in re.split(
            r'[,;/|]',
            scholarship.applicable_category or ''
        )
    ]

    if not scholarship.applicable_category:
        add_check(
            'category', 'review',
            'Category requirement is missing.'
        )

    elif (
        normalize(student.category) in categories
        or any(value in categories for value in [
            'all', 'any', 'all categories', 'any category'
        ])
    ):
        add_check('category', 'pass', 'Student category matches.')

    else:
        add_check(
            'category', 'fail',
            'Student category does not match.'
        )

    # 4. Course
    courses = [
        normalize(course)
        for course in re.split(
            r'[,;/|]',
            scholarship.eligible_course or ''
        )
    ]

    if not scholarship.eligible_course:
        add_check(
            'course', 'review',
            'Course requirement is not specified.'
        )

    elif (
        normalize(student.course) in courses
        or any(value in courses for value in [
            'all', 'any', 'all courses', 'any course'
        ])
    ):
        add_check('course', 'pass', 'Student course matches.')

    else:
        add_check(
            'course', 'fail',
            'Student course does not match.'
        )

    # 5. Family income
    if scholarship.income_limit is None:
        add_check(
            'income', 'review',
            'Income limit is not specified.'
        )

    elif student.family_income < 0:
        add_check('income', 'review', 'Student income is invalid.')

    elif student.family_income <= scholarship.income_limit:
        add_check(
            'income', 'pass',
            'Family income is within the limit.'
        )

    else:
        add_check(
            'income', 'fail',
            'Family income exceeds the limit.'
        )

    # 6. Academic requirements
    requirement = normalize(scholarship.academic_requirement)

    match = re.fullmatch(
        r'(?:minimum|at least)\s+(\d+(?:\.\d+)?)\s*(?:percent|percentage|%)',
        requirement
    )

    if not match:
        add_check(
            'academic_score',
            'review',
            'Academic requirement needs manual review.'
        )

    elif not 0 <= student.academic_score <= 100:
        add_check(
            'academic_score',
            'review',
            'Academic score is invalid.'
        )

    else:
        minimum_score = Decimal(match.group(1))

        if not 0 <= minimum_score <= 100:
            add_check(
                'academic_score',
                'review',
                'Stored academic requirement is invalid.'
            )

        elif student.academic_score >= minimum_score:
            add_check(
                'academic_score',
                'pass',
                f'Student meets the minimum {minimum_score}% requirement.'
            )

        else:
            add_check(
                'academic_score',
                'fail',
                f'Minimum {minimum_score}% is required.'
            )

    # 7. Additional criteria
    for criterion in scholarship.criteria.all():

        criteria_type = normalize(criterion.criteria_type)
        operator = criterion.comparison_operator.strip()

        actual = None
        expected = None

        if criteria_type == 'course':
            actual = student.course
            expected = criterion.course

        elif criteria_type == 'state':
            actual = student.domicile_state
            expected = criterion.state

        if (
            criteria_type not in ['course', 'state']
            or operator not in ['==', '!=']
            or not normalize(actual)
            or not normalize(expected)
        ):
            result = 'review'
            reason = (
                'Additional eligibility criterion needs manual review.'
            )

        else:
            matches = normalize(actual) == normalize(expected)

            passed = (
                matches if operator == '==' else not matches
            )

            result = 'pass' if passed else 'fail'

            reason = (
                f"Student value '{actual}' "
                f"{'satisfies' if passed else 'does not satisfy'} "
                f"the condition {operator} '{expected}'."
            )

        add_check(
            criterion.criteria_name,
            result,
            reason,
            mandatory=criterion.is_mandatory
        )

        checks[-1].update({
            'criteria_id': criterion.criteria_id,
            'actual_value': actual,
            'expected_value': expected
        })

    # 8. Final eligibility result
    mandatory_checks = [
        check for check in checks if check['mandatory']
    ]

    if any(check['result'] == 'fail' for check in mandatory_checks):
        status = 'not_eligible'

    elif any(check['result'] == 'review' for check in mandatory_checks):
        status = 'needs_review'

    else:
        status = 'eligible'

    return {
        'scholarship_id': scholarship.scholarship_id,
        'scholarship_name': scholarship.scholarship_name,
        'status': status,
        'checks': checks
    }