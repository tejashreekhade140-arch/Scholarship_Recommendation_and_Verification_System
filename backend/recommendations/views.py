from rest_framework import status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User, StudentProfile

from .services import (
    generate_recommendations,
    save_recommendations
)


class RecommendationView(APIView):

    permission_classes = [IsAuthenticated]

    def get_student(self, request):

        if request.user.role != User.RoleChoices.STUDENT:
            raise PermissionDenied(
                'Only students can access recommendations.'
            )

        student = StudentProfile.objects.filter(
            user=request.user
        ).first()

        if student is None:
            raise NotFound(
                'Please complete your student profile first.'
            )

        return student

    def get(self, request):

        student = self.get_student(request)

        result = generate_recommendations(student)

        return Response(
            result,
            status=status.HTTP_200_OK,
            headers={'Cache-Control': 'no-store'}
        )

    def post(self, request):

        student = self.get_student(request)

        result = save_recommendations(student)

        return Response(
            {
                'message': 'Recommendations saved successfully.',
                **result
            },
            status=status.HTTP_200_OK,
            headers={'Cache-Control': 'no-store'}
        )