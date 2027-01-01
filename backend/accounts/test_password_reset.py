from datetime import timedelta
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import User, PasswordResetOTP


@override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'
)
class PasswordResetTests(TestCase):

    def setUp(self):

        self.email = 'password-reset-test@example.com'

        self.user = User.objects.create_user(
            email=self.email,
            name='Test Student',
            password='TemporaryTest@2026!',
            role=User.RoleChoices.STUDENT
        )

        self.correct_otp = '123456'

        with patch(
            'accounts.services.generate_otp',
            return_value=self.correct_otp
        ):
            with self.captureOnCommitCallbacks(execute=True):

                response = self.client.post(
                    reverse('forgot-password'),
                    {'email': self.email},
                    content_type='application/json'
                )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            PasswordResetOTP.objects.filter(
                user=self.user,
                is_used=False
            ).exists()
        )

    def test_invalid_otp(self):

        response = self.client.post(
            reverse('verify-otp'),
            {
                'email': self.email,
                'otp': '654321'
            },
            content_type='application/json'
        )

        self.assertEqual(response.status_code, 400)

        record = PasswordResetOTP.objects.get(user=self.user)

        self.assertEqual(record.failed_attempts, 1)

    def test_expired_otp(self):

        PasswordResetOTP.objects.filter(
            user=self.user
        ).update(
            otp_expiry=timezone.now() - timedelta(seconds=1)
        )

        response = self.client.post(
            reverse('verify-otp'),
            {
                'email': self.email,
                'otp': self.correct_otp
            },
            content_type='application/json'
        )

        self.assertEqual(response.status_code, 400)