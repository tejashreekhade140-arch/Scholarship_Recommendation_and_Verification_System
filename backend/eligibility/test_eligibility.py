from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APIClient

from accounts.models import User, StudentProfile
from scholarships.models import Scholarship, ScholarshipVerification

from .services import evaluate_eligibility


class EligibilityTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.user = User.objects.create_user(
            email='eligibility-test@example.com',
            name='Test Student',
            password='TemporaryTest@2026!',
            role=User.RoleChoices.STUDENT
        )

        cls.admin = User.objects.create_user(
            email='eligibility-admin@example.com',
            name='Test Admin',
            password='TemporaryAdmin@2026!',
            role=User.RoleChoices.ADMIN
        )

        cls.admin.is_staff = True
        cls.admin.save(update_fields=['is_staff'])

        cls.profile = StudentProfile.objects.create(
            user=cls.user,
            dob=date(2003, 1, 1),
            course='MCA',
            category='SC',
            family_income=Decimal('200000'),
            domicile_state='Maharashtra',
            academic_score=Decimal('70')
        )

        cls.scholarship = Scholarship.objects.create(
            scholarship_name='Test Scholarship',
            provider_name='Test Provider',
            applicable_category='SC',
            scholarship_status='Active',
            deadline=timezone.localdate() + timedelta(days=30),
            income_limit=Decimal('300000'),
            eligible_course='MCA',
            academic_requirement='Minimum 65 percent'
        )

        ScholarshipVerification.objects.create(
            scholarship=cls.scholarship,
            user=cls.admin,
            verification_status='Verified',
            source_url='https://example.com/scholarship',
            verified_at=timezone.now(),
            remarks='Verified test scholarship'
        )

    def setUp(self):

        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

        self.url = reverse(
            'eligibility-check',
            args=[self.scholarship.pk]
        )

    def test_eligible_student(self):

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['status'], 'eligible')

    def test_ineligible_student(self):

        self.profile.category = 'OBC'
        self.profile.academic_score = Decimal('55')
        self.profile.save()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['status'], 'not_eligible')

    def test_expired_scholarship(self):

        self.scholarship.deadline = (
            timezone.localdate() - timedelta(days=1)
        )

        self.scholarship.save()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

        result = evaluate_eligibility(
            self.profile,
            self.scholarship
        )

        self.assertEqual(result['status'], 'not_eligible')

    def test_manual_review(self):

        self.scholarship.academic_requirement = (
            'Minimum 7.5 CGPA'
        )

        self.scholarship.save()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['status'], 'needs_review')

    def test_unauthenticated_user(self):

        client = APIClient()
        response = client.get(self.url)

        self.assertEqual(response.status_code, 401)

    def test_missing_student_profile(self):

        self.profile.delete()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

    def test_missing_scholarship(self):

        url = reverse(
            'eligibility-check',
            args=[999999]
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)

    def test_unverified_scholarship(self):

        ScholarshipVerification.objects.filter(
            scholarship=self.scholarship
        ).delete()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

    def test_pending_scholarship(self):

        ScholarshipVerification.objects.create(
            scholarship=self.scholarship,
            user=self.admin,
            verification_status='Pending',
            remarks='Pending review'
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

    def test_rejected_scholarship(self):

        ScholarshipVerification.objects.create(
            scholarship=self.scholarship,
            user=self.admin,
            verification_status='Rejected',
            remarks='Test rejection'
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

    def test_inactive_scholarship(self):

        self.scholarship.scholarship_status = 'Inactive'
        self.scholarship.save()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)