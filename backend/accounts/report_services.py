from datetime import timedelta

from django.db.models import (
    Count,
    OuterRef,
    Subquery,
    Value,
    CharField
)

from django.db.models.functions import Coalesce
from django.utils import timezone

from accounts.models import User, StudentProfile

from scholarships.models import (
    Scholarship,
    ScholarshipVerification
)

from recommendations.models import Recommendation
from reminders.models import DeadlineReminder
from scholarship_importer.models import PendingScholarship


REPORT_TITLES = {
    'students': 'Student Report',
    'scholarships': 'Scholarship Report',
    'verifications': 'Scholarship Verification Report',
    'recommendations': 'Recommendation Report',
    'imports': 'Imported Scholarship Report',
    'reminders': 'Deadline Reminder Report'
}


def add_metrics(rows, section, metrics):

    for name, count in metrics.items():

        rows.append({
            'section': section,
            'metric': name,
            'count': count
        })


def add_grouped_counts(
    rows,
    section,
    queryset,
    field,
    expected=None
):

    counts = {
        str(value): 0
        for value in (expected or [])
    }

    records = queryset.order_by().values(
        field
    ).annotate(
        total=Count('pk')
    )

    for record in records:

        value = record[field]

        label = (
            'Not specified'
            if value is None or value == ''
            else str(value)
        )

        counts[label] = counts.get(label, 0) + record['total']

    add_metrics(rows, section, counts)


def get_scholarships_with_verification():

    latest = ScholarshipVerification.objects.filter(
        scholarship_id=OuterRef('pk')
    ).order_by(
        '-created_at', '-pk'
    ).values(
        'verification_status'
    )[:1]

    return Scholarship.objects.annotate(
        current_verification_status=Coalesce(
            Subquery(
                latest,
                output_field=CharField()
            ),
            Value('Unverified')
        )
    )


def student_report():

    rows = []

    students = User.objects.filter(
        role=User.RoleChoices.STUDENT
    )

    profiles = StudentProfile.objects.filter(
        user__role=User.RoleChoices.STUDENT
    )

    total = students.count()

    active = students.filter(is_active=True).count()

    with_profiles = profiles.count()

    add_metrics(rows, 'Summary', {
        'Total students': total,
        'Active students': active,
        'Inactive students': total - active,
        'Students with profiles': with_profiles,
        'Students without profiles': total - with_profiles
    })

    add_grouped_counts(
        rows,
        'Course',
        profiles,
        'course'
    )

    add_grouped_counts(
        rows,
        'Category',
        profiles,
        'category'
    )

    add_grouped_counts(
        rows,
        'Domicile state',
        profiles,
        'domicile_state'
    )

    return rows


def scholarship_report():

    rows = []

    today = timezone.localdate()

    scholarships = get_scholarships_with_verification()

    open_scholarships = scholarships.filter(
        scholarship_status__iexact='Active',
        deadline__gte=today
    ).exclude(
        current_verification_status='Rejected'
    )

    add_metrics(rows, 'Summary', {
        'Total scholarships': scholarships.count(),
        'Open scholarships': open_scholarships.count(),
        'Expired scholarships': scholarships.filter(
            deadline__lt=today
        ).count(),
        'Rejected scholarships': scholarships.filter(
            current_verification_status='Rejected'
        ).count(),
        'Deadlines within 30 days': open_scholarships.filter(
            deadline__lte=today + timedelta(days=30)
        ).count()
    })

    add_grouped_counts(
        rows,
        'Scholarship status',
        scholarships,
        'scholarship_status'
    )

    return rows


def verification_report():

    rows = []

    scholarships = get_scholarships_with_verification()

    add_metrics(rows, 'Summary', {
        'Total scholarships': scholarships.count(),
        'Verification history records':
            ScholarshipVerification.objects.count()
    })

    add_grouped_counts(
        rows,
        'Current verification status',
        scholarships,
        'current_verification_status',
        expected=[
            'Verified',
            'Pending',
            'Rejected',
            'Unverified'
        ]
    )

    return rows


def recommendation_report():

    rows = []

    recommendations = Recommendation.objects.all()

    add_metrics(rows, 'Summary', {
        'Total stored records': recommendations.count()
    })

    add_grouped_counts(
        rows,
        'Recommendation status',
        recommendations,
        'recommend_status',
        expected=[
            'Recommended',
            'Needs Review',
            'Not Recommended',
            'Saved'
        ]
    )

    return rows


def import_report():

    rows = []

    imports = PendingScholarship.objects.all()

    add_metrics(rows, 'Summary', {
        'Total imported records': imports.count()
    })

    add_grouped_counts(
        rows,
        'Review status',
        imports,
        'review_status',
        expected=[
            'Pending',
            'Approved',
            'Rejected'
        ]
    )

    add_grouped_counts(
        rows,
        'Source',
        imports,
        'source_name'
    )

    return rows


def reminder_report():

    rows = []

    reminders = DeadlineReminder.objects.all()

    add_metrics(rows, 'Summary', {
        'Total reminder records': reminders.count()
    })

    add_grouped_counts(
        rows,
        'Delivery status',
        reminders,
        'status',
        expected=[
            'Pending',
            'Sent',
            'Failed',
            'Cancelled',
            'Expired'
        ]
    )

    add_grouped_counts(
        rows,
        'Days before deadline',
        reminders,
        'reminder_days_before',
        expected=[7, 2]
    )

    return rows


REPORT_BUILDERS = {
    'students': student_report,
    'scholarships': scholarship_report,
    'verifications': verification_report,
    'recommendations': recommendation_report,
    'imports': import_report,
    'reminders': reminder_report
}


def generate_report(report_type):

    builder = REPORT_BUILDERS[report_type]

    return {
        'report_type': report_type,
        'report_title': REPORT_TITLES[report_type],
        'generated_at': timezone.now(),
        'columns': ['section', 'metric', 'count'],
        'rows': builder()
    }