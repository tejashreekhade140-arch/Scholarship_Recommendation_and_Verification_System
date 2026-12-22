from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APIClient

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken
)

from .models import User, StudentProfile, PasswordResetOTP


class AdminStudentTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.password = 'TemporaryStudent@2026!'

        cls.admin = User.objects.create_user(
            email='management-admin@example.com',
            name='Test Admin',
            password='TemporaryAdmin@2026!',
            role=User.RoleChoices.ADMIN
        )

        cls.admin.is_staff = True
        cls.admin.save(update_fields=['is_staff'])

        cls.student = User.objects.create_user(
            email='student-one@example.com',
            name='Student One',
            password=cls.password,
            role=User.RoleChoices.STUDENT
        )

        cls.inactive_student = User.objects.create_user(
            email='student-two@example.com',
            name='Student Two',
            password=cls.password,
            role=User.RoleChoices.STUDENT
        )

        cls.inactive_student.is_active = False

        cls.inactive_student.save(
            update_fields=['is_active']
        )

        cls.profile = StudentProfile.objects.create(
            user=cls.student,
            dob=date(2003, 1, 1),
            course='MCA',
            category='SC',
            family_income=Decimal('200000'),
            domicile_state='Maharashtra',
            academic_score=Decimal('70')
        )

    def setUp(self):

        self.client = APIClient()

        self.client.force_authenticate(user=self.admin)

        self.list_url = reverse('admin-student-list')

        self.detail_url = reverse(
            'admin-student-detail',
            args=[self.student.pk]
        )

        self.status_url = reverse(
            'admin-student-status',
            args=[self.student.pk]
        )

    def test_student_list(self):

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 2)

        for student in response.data['results']:

            self.assertEqual(student['role'], 'Student')
            self.assertNotIn('password', student)
            self.assertNotIn('reset_token', student)

    def test_student_detail(self):

        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['has_profile'])
        self.assertEqual(
            response.data['profile']['course'],
            'MCA'
        )

        self.assertNotIn('password', response.data)
        self.assertNotIn('reset_token', response.data)

    def test_missing_profile(self):

        url = reverse(
            'admin-student-detail',
            args=[self.inactive_student.pk]
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data['has_profile'])
        self.assertIsNone(response.data['profile'])

    def test_search_students(self):

        response = self.client.get(
            self.list_url,
            {'search': 'Student One'}
        )

        self.assertEqual(response.data['count'], 1)

        self.assertEqual(
            response.data['results'][0]['user_id'],
            self.student.pk
        )

    def test_account_status_filter(self):

        active = self.client.get(
            self.list_url,
            {'status': 'active'}
        )

        inactive = self.client.get(
            self.list_url,
            {'status': 'inactive'}
        )

        self.assertEqual(active.data['count'], 1)
        self.assertEqual(inactive.data['count'], 1)

    def test_profile_filter(self):

        complete = self.client.get(
            self.list_url,
            {'profile': 'complete'}
        )

        incomplete = self.client.get(
            self.list_url,
            {'profile': 'incomplete'}
        )

        self.assertEqual(complete.data['count'], 1)
        self.assertEqual(incomplete.data['count'], 1)

    def test_invalid_filters(self):

        response = self.client.get(
            self.list_url,
            {'status': 'invalid'}
        )

        self.assertEqual(response.status_code, 400)

        response = self.client.get(
            self.list_url,
            {'profile': 'invalid'}
        )

        self.assertEqual(response.status_code, 400)

    def test_pagination(self):

        response = self.client.get(
            self.list_url,
            {'page_size': 1}
        )

        self.assertEqual(response.data['count'], 2)
        self.assertEqual(len(response.data['results']), 1)
        self.assertIsNotNone(response.data['next'])

    def test_unauthorized_access(self):

        self.client.force_authenticate(user=None)

        self.assertEqual(
            self.client.get(self.list_url).status_code,
            401
        )

        self.assertEqual(
            self.client.patch(
                self.status_url,
                {'is_active': False},
                format='json'
            ).status_code,
            401
        )

    def test_student_access_denied(self):

        self.client.force_authenticate(user=self.student)

        self.assertEqual(
            self.client.get(self.list_url).status_code,
            403
        )

        self.assertEqual(
            self.client.get(self.detail_url).status_code,
            403
        )

        self.assertEqual(
            self.client.patch(
                self.status_url,
                {'is_active': False},
                format='json'
            ).status_code,
            403
        )

    def test_admin_account_protected(self):

        url = reverse(
            'admin-student-status',
            args=[self.admin.pk]
        )

        response = self.client.patch(
            url,
            {'is_active': False},
            format='json'
        )

        self.assertEqual(response.status_code, 404)

        self.admin.refresh_from_db()

        self.assertTrue(self.admin.is_active)

    def test_invalid_status(self):

        response = self.client.patch(
            self.status_url,
            {},
            format='json'
        )

        self.assertEqual(response.status_code, 400)

    def test_deactivate_and_reactivate(self):

        response = self.client.patch(
            self.status_url,
            {'is_active': False},
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        self.student.refresh_from_db()

        self.assertFalse(self.student.is_active)

        self.assertTrue(
            StudentProfile.objects.filter(
                user=self.student
            ).exists()
        )

        response = self.client.patch(
            self.status_url,
            {'is_active': True},
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        self.student.refresh_from_db()

        self.assertTrue(self.student.is_active)

    def test_reset_and_refresh_token_invalidation(self):

        refresh = RefreshToken.for_user(self.student)

        self.student.reset_token = 'test-hashed-token'
        self.student.token_used = False

        self.student.token_expiry = (
            timezone.now() + timedelta(minutes=10)
        )

        self.student.save(update_fields=[
            'reset_token',
            'token_used',
            'token_expiry'
        ])

        record = PasswordResetOTP.objects.create(
            user=self.student,
            otp_hash='test-hashed-otp',
            otp_expiry=timezone.now() + timedelta(minutes=5),
            is_used=False
        )

        response = self.client.patch(
            self.status_url,
            {'is_active': False},
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        self.student.refresh_from_db()
        record.refresh_from_db()

        self.assertIsNone(self.student.reset_token)
        self.assertTrue(self.student.token_used)
        self.assertTrue(record.is_used)
        self.assertEqual(record.otp_hash, '')

        self.assertTrue(
            BlacklistedToken.objects.filter(
                token__jti=str(refresh['jti'])
            ).exists()
        )

        self.client.patch(
            self.status_url,
            {'is_active': True},
            format='json'
        )

        public_client = APIClient()

        response = public_client.post(
            reverse('auth-token-refresh'),
            {'refresh': str(refresh)},
            format='json'
        )

        self.assertEqual(response.status_code, 401)

    def test_disabled_student_access_and_login(self):

        refresh = RefreshToken.for_user(self.student)

        student_client = APIClient()

        student_client.credentials(
            HTTP_AUTHORIZATION=f'Bearer {refresh.access_token}'
        )

        response = student_client.get(
            reverse('auth-me')
        )

        self.assertEqual(response.status_code, 200)

        self.client.patch(
            self.status_url,
            {'is_active': False},
            format='json'
        )

        response = student_client.get(
            reverse('auth-me')
        )

        self.assertEqual(response.status_code, 401)

        public_client = APIClient()

        response = public_client.post(
            reverse('auth-login'),
            {
                'email': self.student.email,
                'password': self.password
            },
            format='json'
        )

        self.assertEqual(response.status_code, 400)