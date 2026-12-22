from django.utils import timezone

from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from recommendations.models import Recommendation
from recommendations.services import generate_recommendations

from reminders.models import DeadlineReminder
from reminders.serializers import DeadlineReminderSerializer

from .models import User, StudentProfile
from .serializers import UserSerializer, StudentProfileSerializer


def calculate_profile_strength(user, student):

    checks = [
        {
            'name': 'Personal information',
            'complete': bool(
                user.name and user.email
                and student and student.dob
            )
        },
        {
            'name': 'Academic details',
            'complete': bool(
                student
                and student.course
                and student.academic_score is not None
                and 0 <= student.academic_score <= 100
            )
        },
        {
            'name': 'Category',
            'complete': bool(
                student and student.category
            )
        },
        {
            'name': 'Domicile state',
            'complete': bool(
                student and student.domicile_state
            )
        },
        {
            'name': 'Annual family income',
            'complete': bool(
                student
                and student.family_income is not None
                and student.family_income >= 0
            )
        }
    ]

    completed = sum(
        1 for check in checks if check['complete']
    )

    percentage = round(
        completed * 100 / len(checks)
    )

    return {
        'percentage': percentage,
        'is_complete': percentage == 100,
        'checklist': checks
    }


class StudentDashboardView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        if request.user.role != User.RoleChoices.STUDENT:
            raise PermissionDenied(
                'Only students can access this dashboard.'
            )

        student = StudentProfile.objects.filter(
            user=request.user
        ).first()

        today = timezone.localdate()

        data = {
            'user': UserSerializer(request.user).data,
            'profile': (
                StudentProfileSerializer(student).data
                if student else None
            ),
            'today': today,
            'profile_strength': calculate_profile_strength(
                request.user,
                student
            ),
            'stats': {
                'recommended': 0,
                'eligible': 0,
                'needs_review': 0,
                'saved': 0,
                'upcoming_deadlines': 0
            },
            'top_recommendations': [],
            'upcoming_deadlines': [],
            'reminders': []
        }

        if student is None:

            return Response(
                data,
                headers={'Cache-Control': 'no-store'}
            )

        result = generate_recommendations(student)

        saved_records = list(
            Recommendation.objects.filter(
                student=student,
                recommend_status='Saved'
            ).select_related(
                'scholarship'
            ).prefetch_related(
                'scholarship__verifications'
            ).order_by('scholarship__deadline')
        )

        upcoming_deadlines = []

        for record in saved_records:

            scholarship = record.scholarship

            latest_verification = max(
                scholarship.verifications.all(),
                key=lambda item: (
                    item.created_at, item.pk
                ),
                default=None
            )

            is_rejected = (
                latest_verification is not None
                and latest_verification.verification_status
                == 'Rejected'
            )

            if (
                scholarship.scholarship_status.strip().lower()
                != 'active'
                or scholarship.deadline < today
                or is_rejected
            ):
                continue

            upcoming_deadlines.append({
                'scholarship_id': scholarship.pk,
                'scholarship_name': scholarship.scholarship_name,
                'deadline': scholarship.deadline,
                'days_remaining': (
                    scholarship.deadline - today
                ).days
            })

        upcoming_ids = [
            item['scholarship_id']
            for item in upcoming_deadlines
        ]

        reminders = DeadlineReminder.objects.filter(
            student=student,
            scholarship_id__in=upcoming_ids
        ).exclude(
            reminder_status='Cancelled'
        ).select_related(
            'scholarship'
        ).order_by('scheduled_at')

        data['stats'] = {
            'recommended': result['total_recommendations'],
            'eligible': result['total_recommendations'],
            'needs_review': len(result['needs_review']),
            'saved': len(saved_records),
            'upcoming_deadlines': len(upcoming_deadlines)
        }

        data['top_recommendations'] = (
            result['recommendations'][:3]
        )

        data['upcoming_deadlines'] = upcoming_deadlines

        data['reminders'] = DeadlineReminderSerializer(
            reminders,
            many=True
        ).data

        return Response(
            data,
            headers={'Cache-Control': 'no-store'}
        )