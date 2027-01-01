from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User, StudentProfile
from scholarships.visibility import get_public_scholarships
from .services import evaluate_eligibility


class EligibilityCheckView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request, scholarship_id):

        if request.user.role != User.RoleChoices.STUDENT:
            return Response(
                {'error': 'Only students can check eligibility.'},
                status=status.HTTP_403_FORBIDDEN
            )

        student = StudentProfile.objects.filter(
            user=request.user
        ).first()

        if student is None:
            return Response(
                {'error': 'Please complete your student profile first.'},
                status=status.HTTP_404_NOT_FOUND
            )

        scholarship = get_object_or_404(
            get_public_scholarships().prefetch_related('criteria'),
            pk=scholarship_id
        )

        result = evaluate_eligibility(student, scholarship)

        return Response(
            result,
            status=status.HTTP_200_OK,
            headers={'Cache-Control': 'no-store'}
        )