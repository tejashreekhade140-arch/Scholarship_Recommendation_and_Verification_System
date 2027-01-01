from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone

from rest_framework import serializers, status
from rest_framework.exceptions import AuthenticationFailed, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from rest_framework_simplejwt.token_blacklist.models import (
    OutstandingToken,
    BlacklistedToken
)

from .models import User, PasswordResetOTP


class ChangePasswordSerializer(serializers.Serializer):

    current_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False
    )

    new_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        min_length=8
    )

    confirm_password = serializers.CharField(
        write_only=True,
        trim_whitespace=False
    )

    def validate(self, attrs):

        if attrs['new_password'] != attrs['confirm_password']:
            raise serializers.ValidationError({
                'confirm_password': 'Passwords do not match.'
            })

        return attrs


class ChangePasswordView(APIView):

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):

        serializer = ChangePasswordSerializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        user = User.objects.select_for_update().filter(
            pk=request.user.pk,
            is_active=True
        ).first()

        if user is None:
            raise AuthenticationFailed(
                'Your account is unavailable.'
            )

        if user.password != request.user.password:
            raise AuthenticationFailed(
                'Your session has expired. Please log in again.'
            )

        current_password = serializer.validated_data[
            'current_password'
        ]

        new_password = serializer.validated_data[
            'new_password'
        ]

        if not user.check_password(current_password):
            raise ValidationError({
                'current_password': 'Current password is incorrect.'
            })

        if current_password == new_password:
            raise ValidationError({
                'new_password': (
                    'New password must be different from '
                    'the current password.'
                )
            })

        try:
            validate_password(new_password, user=user)

        except DjangoValidationError as error:
            raise ValidationError({
                'new_password': error.messages
            })

        now = timezone.now()

        # Securely update the password.
        user.set_password(new_password)

        # Invalidate existing password reset tokens.
        user.reset_token = None
        user.token_used = True
        user.token_expiry = None

        user.save(update_fields=[
            'password',
            'reset_token',
            'token_used',
            'token_expiry'
        ])

        # Invalidate pending OTP without resetting rate limits.
        PasswordResetOTP.objects.filter(
            user=user
        ).update(
            otp_hash='',
            otp_expiry=None,
            is_used=True,
            updated_at=now
        )

        # Invalidate outstanding refresh tokens.
        tokens = OutstandingToken.objects.filter(
            user=user,
            expires_at__gt=now
        )

        for token in tokens:

            BlacklistedToken.objects.get_or_create(
                token=token
            )

        return Response(
            {
                'message': (
                    'Password changed successfully. '
                    'Please log in again.'
                )
            },
            status=status.HTTP_200_OK,
            headers={'Cache-Control': 'no-store'}
        )