from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.exceptions import PermissionDenied, NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User, StudentProfile
from recommendations.models import EligibilityAnalysis
from scholarships.visibility import get_public_scholarships
from .analysis_services import save_eligibility_analysis


class EligibilityAnalysisView(APIView):

    permission_classes = [IsAuthenticated]

    def get_student(self, request):

        if request.user.role != User.RoleChoices.STUDENT:
            raise PermissionDenied(
                'Only students can access eligibility analysis.'
            )

        student = StudentProfile.objects.filter(
            user=request.user
        ).first()

        if student is None:
            raise NotFound(
                'Please complete your student profile first.'
            )

        return student

    def get(self, request, scholarship_id):

        student = self.get_student(request)

        scholarship = get_object_or_404(
            get_public_scholarships(),
            pk=scholarship_id
        )

        records = list(
            EligibilityAnalysis.objects.filter(
                student=student,
                scholarship=scholarship
            ).order_by('criteria_id').values(
                'check_id',
                'criteria_id',
                'actual_value',
                'expected_value',
                'explanation',
                'result_status',
                'overall_status',
                'created_at'
            )
        )

        return Response({
            'scholarship_id': scholarship.pk,
            'scholarship_name': scholarship.scholarship_name,
            'saved_checks': len(records),
            'overall_status': (
                records[0]['overall_status'] if records else None
            ),
            'analysis': records
        }, status=status.HTTP_200_OK,
            headers={'Cache-Control': 'no-store'})

    def post(self, request, scholarship_id):

        student = self.get_student(request)

        scholarship = get_object_or_404(
            get_public_scholarships(),
            pk=scholarship_id
        )

        result = save_eligibility_analysis(
            student,
            scholarship
        )

        return Response({
            'message': 'Eligibility analysis calculated successfully.',
            **result
        }, status=status.HTTP_200_OK,
            headers={'Cache-Control': 'no-store'})