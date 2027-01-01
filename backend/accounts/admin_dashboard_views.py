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

from rest_framework.response import Response
from rest_framework.views import APIView

from .permissions import IsScholarSpotAdmin

from accounts.models import User, StudentProfile
from scholarships.models import Scholarship, ScholarshipVerification
from recommendations.models import Recommendation
from reminders.models import DeadlineReminder
from scholarship_importer.models import PendingScholarship


def get_status_counts(queryset, field, statuses):

    counts = {
        status: 0 for status in statuses
    }

    records = queryset.order_by().values(field).annotate(
        total=Count('pk')
    )

    for record in records:

        counts[record[field]] = record['total']

    return counts


class AdminDashboardView(APIView):

    permission_classes = [IsScholarSpotAdmin]

    def get(self, request):

        today = timezone.localdate()

        # 1. Student statistics
        students = User.objects.filter(
            role=User.RoleChoices.STUDENT
        )

        total_students = students.count()

        active_students = students.filter(
            is_active=True
        ).count()

        students_with_profiles = StudentProfile.objects.filter(
            user__role=User.RoleChoices.STUDENT
        ).count()

        # 2. Latest scholarship verification
        latest_verification = ScholarshipVerification.objects.filter(
            scholarship_id=OuterRef('pk')
        ).order_by(
            '-created_at', '-pk'
        ).values('verification_status')[:1]

        scholarships = Scholarship.objects.annotate(
            current_verification_status=Coalesce(
                Subquery(
                    latest_verification,
                    output_field=CharField()
                ),
                Value('Unverified')
            )
        )

        verification_counts = get_status_counts(
            scholarships,
            'current_verification_status',
            [
                'Verified',
                'Pending',
                'Rejected',
                'Unverified'
            ]
        )

        open_scholarships = scholarships.filter(
            scholarship_status__iexact='Active',
            deadline__gte=today
        ).exclude(
            current_verification_status='Rejected'
        )

        # 3. Imported scholarship statistics
        import_counts = get_status_counts(
            PendingScholarship.objects.all(),
            'review_status',
            ['Pending', 'Approved', 'Rejected']
        )

        # 4. Recommendation statistics
        recommendation_counts = get_status_counts(
            Recommendation.objects.all(),
            'recommend_status',
            [
                'Recommended',
                'Needs Review',
                'Not Recommended',
                'Saved'
            ]
        )

        # 5. Reminder statistics
        reminder_counts = get_status_counts(
            DeadlineReminder.objects.all(),
            'status',
            [
                'Pending',
                'Sent',
                'Failed',
                'Cancelled',
                'Expired'
            ]
        )

        # 6. Upcoming application deadlines
        upcoming_deadlines = list(
            open_scholarships.filter(
                deadline__lte=today + timedelta(days=30)
            ).order_by(
                'deadline'
            ).values(
                'scholarship_id',
                'scholarship_name',
                'provider_name',
                'deadline',
                'current_verification_status'
            )[:10]
        )

        # 7. Recent imported scholarships
        recent_imports = list(
            PendingScholarship.objects.order_by(
                '-collected_at'
            ).values(
                'pending_id',
                'scholarship_name',
                'source_name',
                'review_status',
                'collected_at'
            )[:5]
        )

        return Response({

            'admin': {
                'name': request.user.name,
                'email': request.user.email,
                'role': request.user.role
            },

            'today': today,

            'stats': {

                'total_students': total_students,

                'active_students': active_students,

                'inactive_students': (
                    total_students - active_students
                ),

                'students_with_profiles': (
                    students_with_profiles
                ),

                'students_without_profiles': (
                    total_students - students_with_profiles
                ),

                'total_scholarships': scholarships.count(),

                'open_scholarships': (
                    open_scholarships.count()
                ),

                'expired_scholarships': scholarships.filter(
                    deadline__lt=today
                ).count(),

                'verified_scholarships': (
                    verification_counts['Verified']
                ),

                'pending_verifications': (
                    verification_counts['Pending']
                ),

                'unverified_scholarships': (
                    verification_counts['Unverified']
                ),

                'rejected_scholarships': (
                    verification_counts['Rejected']
                ),

                'pending_imports': import_counts['Pending'],

                'saved_scholarships': (
                    recommendation_counts['Saved']
                ),

                'pending_reminders': (
                    reminder_counts['Pending']
                ),

                'sent_reminders': (
                    reminder_counts['Sent']
                ),

                'failed_reminders': (
                    reminder_counts['Failed']
                )
            },

            'verification_statuses': verification_counts,

            'import_statuses': import_counts,

            'recommendation_statuses': recommendation_counts,

            'reminder_statuses': reminder_counts,

            'upcoming_deadlines': upcoming_deadlines,

            'recent_imports': recent_imports

        }, headers={'Cache-Control': 'no-store'})