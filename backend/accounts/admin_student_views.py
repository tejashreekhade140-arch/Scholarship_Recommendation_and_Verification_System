from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone

from rest_framework import generics, status
from rest_framework.exceptions import ValidationError
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.views import APIView

from rest_framework_simplejwt.token_blacklist.models import (
    OutstandingToken,
    BlacklistedToken
)

from .models import User, PasswordResetOTP

from .admin_student_serializers import (
    AdminStudentListSerializer,
    AdminStudentDetailSerializer,
    AdminStudentStatusSerializer
)


class IsScholarSpotAdmin(BasePermission):

    def has_permission(self, request, view):

        user = request.user

        return bool(
            user
            and user.is_authenticated
            and user.is_active
            and user.is_staff
            and user.role == User.RoleChoices.ADMIN
        )


class StudentPagination(PageNumberPagination):

    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class AdminStudentListView(generics.ListAPIView):

    permission_classes = [IsScholarSpotAdmin]

    serializer_class = AdminStudentListSerializer

    pagination_class = StudentPagination

    def get_queryset(self):

        queryset = User.objects.filter(
            role=User.RoleChoices.STUDENT
        ).select_related(
            'student_profile'
        ).order_by('user_id')

        search = self.request.query_params.get(
            'search', ''
        ).strip()

        account_status = self.request.query_params.get(
            'status', 'all'
        ).strip().lower()

        profile_status = self.request.query_params.get(
            'profile', 'all'
        ).strip().lower()

        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(email__icontains=search)
            )

        if account_status == 'active':
            queryset = queryset.filter(is_active=True)

        elif account_status == 'inactive':
            queryset = queryset.filter(is_active=False)

        elif account_status != 'all':
            raise ValidationError({
                'status': 'Use active, inactive or all.'
            })

        if profile_status == 'complete':
            queryset = queryset.filter(
                student_profile__isnull=False
            )

        elif profile_status == 'incomplete':
            queryset = queryset.filter(
                student_profile__isnull=True
            )

        elif profile_status != 'all':
            raise ValidationError({
                'profile': 'Use complete, incomplete or all.'
            })

        return queryset


class AdminStudentDetailView(generics.RetrieveAPIView):

    permission_classes = [IsScholarSpotAdmin]

    serializer_class = AdminStudentDetailSerializer

    lookup_field = 'user_id'

    queryset = User.objects.filter(
        role=User.RoleChoices.STUDENT
    ).select_related('student_profile')


class AdminStudentStatusView(APIView):

    permission_classes = [IsScholarSpotAdmin]

    @transaction.atomic
    def patch(self, request, user_id):

        serializer = AdminStudentStatusSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        student = get_object_or_404(
            User.objects.select_for_update().filter(
                role=User.RoleChoices.STUDENT
            ),
            user_id=user_id
        )

        new_status = serializer.validated_data['is_active']

        student.is_active = new_status

        if not new_status:

            student.reset_token = None
            student.token_used = True
            student.token_expiry = None

            student.save(update_fields=[
                'is_active',
                'reset_token',
                'token_used',
                'token_expiry'
            ])

            PasswordResetOTP.objects.filter(
                user=student
            ).update(
                is_used=True,
                otp_hash='',
                otp_expiry=None
            )

            tokens = OutstandingToken.objects.filter(
                user=student,
                expires_at__gt=timezone.now()
            )

            for token in tokens:
                BlacklistedToken.objects.get_or_create(
                    token=token
                )

        else:
            student.save(update_fields=['is_active'])

        message = (
            'Student account activated successfully.'
            if new_status
            else 'Student account deactivated successfully.'
        )

        return Response(
            {
                'message': message,
                'student': AdminStudentListSerializer(
                    student
                ).data
            },
            status=status.HTTP_200_OK,
            headers={'Cache-Control': 'no-store'}
        )