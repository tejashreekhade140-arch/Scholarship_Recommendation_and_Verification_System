from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APITestCase, APIClient
from rest_framework import status

from .models import User, PasswordResetOTP
from .services import (
    hash_otp,
    hash_reset_token,
    verify_password_reset_otp,
    reset_user_password
)


class ChangePasswordTests(APITestCase):

    OLD_PASSWORD = 'River@Cedar784!'
    NEW_PASSWORD = 'Orchid@Valley926!'

    def setUp(self):

        self.student = User(
            name='Test Student',
            email='student@example.com',
            role='Student',
            is_active=True
        )

        self.student.set_password(self.OLD_PASSWORD)
        self.student.save()

        self.admin = User(
            name='Test Admin',
            email='admin@example.com',
            role='Admin',
            is_active=True,
            is_staff=True
        )

        self.admin.set_password(self.OLD_PASSWORD)
        self.admin.save()

        self.url = reverse('auth-change-password')
        self.login_url = reverse('auth-login')
        self.me_url = reverse('auth-me')
        self.refresh_url = reverse('auth-token-refresh')

        self.payload = {
            'current_password': self.OLD_PASSWORD,
            'new_password': self.NEW_PASSWORD,
            'confirm_password': self.NEW_PASSWORD
        }

    def login(self, user, password):

        client = APIClient()

        return client.post(
            self.login_url,
            {
                'email': user.email,
                'password': password
            },
            format='json'
        )

    def authenticate(self, user):

        response = self.login(
            user,
            self.OLD_PASSWORD
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        tokens = response.data['tokens']

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {tokens['access']}"
        )

        return tokens

    def test_student_change_password(self):

        self.authenticate(self.student)

        old_hash = self.student.password

        response = self.client.post(
            self.url,
            self.payload,
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        self.student.refresh_from_db()

        self.assertNotEqual(
            self.student.password,
            old_hash
        )

        self.assertTrue(
            self.student.check_password(self.NEW_PASSWORD)
        )

        self.assertFalse(
            self.student.check_password(self.OLD_PASSWORD)
        )

        self.assertNotIn('password', response.data)

    def test_admin_change_password(self):

        self.authenticate(self.admin)

        response = self.client.post(
            self.url,
            self.payload,
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        self.admin.refresh_from_db()

        self.assertTrue(
            self.admin.check_password(self.NEW_PASSWORD)
        )

    def test_wrong_current_password(self):

        self.authenticate(self.student)

        data = {
            **self.payload,
            'current_password': 'WrongPassword123!'
        }

        response = self.client.post(
            self.url,
            data,
            format='json'
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('current_password', response.data)

        self.student.refresh_from_db()

        self.assertTrue(
            self.student.check_password(self.OLD_PASSWORD)
        )

    def test_password_confirmation_mismatch(self):

        self.authenticate(self.student)

        data = {
            **self.payload,
            'confirm_password': 'DifferentPassword123!'
        }

        response = self.client.post(
            self.url,
            data,
            format='json'
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('confirm_password', response.data)

    def test_weak_password(self):

        self.authenticate(self.student)

        data = {
            **self.payload,
            'new_password': '12345678',
            'confirm_password': '12345678'
        }

        response = self.client.post(
            self.url,
            data,
            format='json'
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('new_password', response.data)

    def test_same_password_rejected(self):

        self.authenticate(self.student)

        data = {
            **self.payload,
            'new_password': self.OLD_PASSWORD,
            'confirm_password': self.OLD_PASSWORD
        }

        response = self.client.post(
            self.url,
            data,
            format='json'
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('new_password', response.data)

    def test_unauthenticated_access(self):

        response = self.client.post(
            self.url,
            self.payload,
            format='json'
        )

        self.assertEqual(response.status_code, 401)

    def test_login_after_password_change(self):

        self.authenticate(self.student)

        response = self.client.post(
            self.url,
            self.payload,
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        old_login = self.login(
            self.student,
            self.OLD_PASSWORD
        )

        self.assertIn(
            old_login.status_code,
            [400, 401]
        )

        new_login = self.login(
            self.student,
            self.NEW_PASSWORD
        )

        self.assertEqual(new_login.status_code, 200)

        new_client = APIClient()

        access = new_login.data['tokens']['access']

        new_client.credentials(
            HTTP_AUTHORIZATION=f'Bearer {access}'
        )

        self.assertEqual(
            new_client.get(self.me_url).status_code,
            200
        )

    def test_old_tokens_invalidated(self):

        first_tokens = self.authenticate(self.student)
        second_tokens = self.authenticate(self.student)

        response = self.client.post(
            self.url,
            self.payload,
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        for tokens in [first_tokens, second_tokens]:

            old_client = APIClient()

            old_client.credentials(
                HTTP_AUTHORIZATION=(
                    f"Bearer {tokens['access']}"
                )
            )

            response = old_client.get(self.me_url)

            self.assertEqual(
                response.status_code,
                401
            )

            refresh_client = APIClient()

            response = refresh_client.post(
                self.refresh_url,
                {'refresh': tokens['refresh']},
                format='json'
            )

            self.assertEqual(
                response.status_code,
                401
            )

    def test_pending_otp_and_reset_token_invalidated(self):

        self.authenticate(self.student)

        now = timezone.now()

        otp = '123456'
        reset_token = 'test-password-reset-token'

        otp_record = PasswordResetOTP.objects.create(
            user=self.student,
            otp_hash=hash_otp(self.student.pk, otp),
            otp_expiry=now + timedelta(minutes=5),
            is_used=False,
            send_count=2,
            last_sent_at=now,
            send_window_started_at=now
        )

        self.student.reset_token = hash_reset_token(
            self.student.pk,
            reset_token
        )

        self.student.token_used = False

        self.student.token_expiry = (
            now + timedelta(minutes=10)
        )

        self.student.save()

        response = self.client.post(
            self.url,
            self.payload,
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        self.student.refresh_from_db()
        otp_record.refresh_from_db()

        self.assertIsNone(self.student.reset_token)
        self.assertTrue(self.student.token_used)
        self.assertIsNone(self.student.token_expiry)

        self.assertTrue(otp_record.is_used)
        self.assertEqual(otp_record.otp_hash, '')
        self.assertIsNone(otp_record.otp_expiry)

        # Existing OTP rate limits must be preserved.
        self.assertEqual(otp_record.send_count, 2)
        self.assertEqual(otp_record.last_sent_at, now)

        self.assertIsNone(
            verify_password_reset_otp(
                self.student.email,
                otp
            )
        )

        self.assertFalse(
            reset_user_password(
                self.student.email,
                reset_token,
                'AnotherSecurePassword987!'
            )
        )

    def test_account_isolation(self):

        admin_tokens = self.authenticate(self.admin)

        self.authenticate(self.student)

        response = self.client.post(
            self.url,
            self.payload,
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        self.admin.refresh_from_db()

        self.assertTrue(
            self.admin.check_password(self.OLD_PASSWORD)
        )

        admin_client = APIClient()

        admin_client.credentials(
            HTTP_AUTHORIZATION=(
                f"Bearer {admin_tokens['access']}"
            )
        )

        response = admin_client.get(self.me_url)

        self.assertEqual(response.status_code, 200)