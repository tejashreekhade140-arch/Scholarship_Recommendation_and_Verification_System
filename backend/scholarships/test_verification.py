from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APIClient

from accounts.models import User, StudentProfile
from scholarships.models import Scholarship, ScholarshipVerification


class ScholarshipVerificationTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.admin = User.objects.create_user(
            email='verification-admin@example.com',
            name='Test Admin',
            password='TemporaryAdmin@2026!',
            role='Admin'
        )

        if not cls.admin.is_staff:
            cls.admin.is_staff = True
            cls.admin.save(update_fields=['is_staff'])

        cls.student = User.objects.create_user(
            email='verification-student@example.com',
            name='Test Student',
            password='TemporaryStudent@2026!',
            role=User.RoleChoices.STUDENT
        )

        StudentProfile.objects.create(
            user=cls.student,
            dob=date(2003, 1, 1),
            course='MCA',
            category='SC',
            family_income=Decimal('200000'),
            domicile_state='Maharashtra',
            academic_score=Decimal('70')
        )

        cls.scholarship = Scholarship.objects.create(
            scholarship_name='Verification Test Scholarship',
            provider_name='Test Provider',
            applicable_category='SC',
            scholarship_status='Active',
            deadline=timezone.localdate() + timedelta(days=30),
            income_limit=Decimal('300000'),
            eligible_course='MCA',
            academic_requirement='Minimum 65 percent',
            amount=Decimal('35000')
        )

    def setUp(self):

        self.client = APIClient()
        self.client.force_authenticate(user=self.admin)

        self.url = reverse(
            'scholarship-verification',
            args=[self.scholarship.pk]
        )

        self.detail_url = reverse(
            'scholarship-detail',
            args=[self.scholarship.pk]
        )

    def test_verify_scholarship(self):

        response = self.client.post(self.url, {
            'verification_status': 'Verified',
            'source_url': 'https://example.com',
            'remarks': 'Test verification'
        }, format='json')

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.data['verification_status'],
            'Verified'
        )
        self.assertEqual(response.data['user'], self.admin.pk)
        self.assertIsNotNone(response.data['verified_at'])

    def test_reject_scholarship(self):

        response = self.client.post(self.url, {
            'verification_status': 'Rejected',
            'remarks': 'Invalid source'
        }, format='json')

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.data['verification_status'],
            'Rejected'
        )
        self.assertIsNone(response.data['verified_at'])

    def test_pending_verification(self):

        response = self.client.post(self.url, {
            'verification_status': 'Pending'
        }, format='json')

        self.assertEqual(response.status_code, 201)

    def test_missing_source_url(self):

        response = self.client.post(self.url, {
            'verification_status': 'Verified'
        }, format='json')

        self.assertEqual(response.status_code, 400)
        self.assertIn('source_url', response.data)

    def test_missing_rejection_reason(self):

        response = self.client.post(self.url, {
            'verification_status': 'Rejected'
        }, format='json')

        self.assertEqual(response.status_code, 400)
        self.assertIn('remarks', response.data)

    def test_invalid_status(self):

        response = self.client.post(self.url, {
            'verification_status': 'Invalid'
        }, format='json')

        self.assertEqual(response.status_code, 400)

    def test_unauthorized_access(self):

        self.client.force_authenticate(user=None)

        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 401)

        response = self.client.post(self.url, {
            'verification_status': 'Pending'
        }, format='json')

        self.assertEqual(response.status_code, 401)

    def test_student_access_denied(self):

        self.client.force_authenticate(user=self.student)

        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

        response = self.client.post(self.url, {
            'verification_status': 'Pending'
        }, format='json')

        self.assertEqual(response.status_code, 403)

    def test_verification_history(self):

        self.client.post(self.url, {
            'verification_status': 'Verified',
            'source_url': 'https://example.com'
        }, format='json')

        self.client.post(self.url, {
            'verification_status': 'Rejected',
            'remarks': 'Source no longer valid'
        }, format='json')

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)
        self.assertEqual(
            response.data[0]['verification_status'],
            'Rejected'
        )

    def test_public_verification_status(self):

        self.client.post(self.url, {
            'verification_status': 'Verified',
            'source_url': 'https://example.com'
        }, format='json')

        self.client.force_authenticate(user=None)

        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data['verification_status'],
            'Verified'
        )

    def test_unverified_scholarship(self):

        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data['verification_status'],
            'Unverified'
        )

    def test_rejected_scholarship_not_recommended(self):

        self.client.post(self.url, {
            'verification_status': 'Rejected',
            'remarks': 'Invalid source'
        }, format='json')

        self.client.force_authenticate(user=self.student)

        response = self.client.get(
            reverse('student-recommendations')
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data['total_recommendations'],
            0
        )