from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User, StudentProfile
from recommendations.models import Recommendation
from scholarships.visibility import get_public_scholarships

from .models import DeadlineReminder
from .serializers import DeadlineReminderSerializer


class DeadlineReminderListView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        if request.user.role != User.RoleChoices.STUDENT:
            raise PermissionDenied(
                'Only students can access reminders.'
            )

        student = StudentProfile.objects.filter(
            user=request.user
        ).first()

        if student is None:
            raise NotFound(
                'Please complete your student profile first.'
            )

        saved_ids = Recommendation.objects.filter(
            student=student,
            recommend_status='Saved'
        ).values_list('scholarship_id', flat=True)

        available_ids = get_public_scholarships().filter(
            pk__in=saved_ids
        ).values_list('pk', flat=True)

        reminders = DeadlineReminder.objects.filter(
            student=student,
            scholarship_id__in=available_ids
        ).exclude(
            reminder_status='Cancelled'
        ).select_related(
            'scholarship'
        ).order_by('scheduled_at')

        serializer = DeadlineReminderSerializer(
            reminders,
            many=True
        )

        return Response({
            'total_reminders': len(serializer.data),
            'reminders': serializer.data
        }, headers={'Cache-Control': 'no-store'})