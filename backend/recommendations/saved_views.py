from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User, StudentProfile
from scholarships.models import Scholarship
from scholarships.serializers import ScholarshipSerializer
from reminders.serializers import DeadlineReminderSerializer
from eligibility.services import evaluate_eligibility

from .models import Recommendation
from .saved_services import save_scholarship, unsave_scholarship
from .services import calculate_match_score


class SavedScholarshipBaseView(APIView):

    permission_classes = [IsAuthenticated]

    def get_student(self, request):

        if request.user.role != User.RoleChoices.STUDENT:
            raise PermissionDenied(
                'Only students can access saved scholarships.'
            )

        student = StudentProfile.objects.filter(
            user=request.user
        ).first()

        if student is None:
            raise NotFound(
                'Please complete your student profile first.'
            )

        return student


class SavedScholarshipListView(SavedScholarshipBaseView):

    def get(self, request):

        student = self.get_student(request)

        records = Recommendation.objects.filter(
            student=student,
            recommend_status='Saved'
        ).select_related(
            'scholarship'
        ).prefetch_related(
            'scholarship__criteria',
            'scholarship__verifications'
        ).order_by('scholarship__deadline')

        saved_scholarships = []

        for record in records:

            scholarship = record.scholarship

            result = evaluate_eligibility(
                student,
                scholarship
            )

            data = dict(
                ScholarshipSerializer(scholarship).data
            )

            data.update({
                'recommend_id': record.recommend_id,
                'is_saved': True,
                'eligibility_status': result['status'],
                'match_score': calculate_match_score(
                    result['checks']
                )
            })

            saved_scholarships.append(data)

        return Response({
            'total_saved': len(saved_scholarships),
            'saved_scholarships': saved_scholarships
        }, status=status.HTTP_200_OK,
            headers={'Cache-Control': 'no-store'})


class SavedScholarshipDetailView(SavedScholarshipBaseView):

    def post(self, request, scholarship_id):

        student = self.get_student(request)

        scholarship = get_object_or_404(
            Scholarship,
            pk=scholarship_id
        )

        record, reminders = save_scholarship(
            student,
            scholarship
        )

        return Response({
            'message': 'Scholarship saved successfully.',
            'scholarship_id': scholarship.pk,
            'recommend_id': record.recommend_id,
            'is_saved': True,
            'reminders': DeadlineReminderSerializer(
                reminders,
                many=True
            ).data
        }, status=status.HTTP_200_OK,
            headers={'Cache-Control': 'no-store'})

    def delete(self, request, scholarship_id):

        student = self.get_student(request)

        scholarship = get_object_or_404(
            Scholarship,
            pk=scholarship_id
        )

        cancelled_count = unsave_scholarship(
            student,
            scholarship
        )

        return Response({
            'message': 'Scholarship removed from saved list.',
            'scholarship_id': scholarship.pk,
            'is_saved': False,
            'cancelled_reminders': cancelled_count
        }, status=status.HTTP_200_OK,
            headers={'Cache-Control': 'no-store'})