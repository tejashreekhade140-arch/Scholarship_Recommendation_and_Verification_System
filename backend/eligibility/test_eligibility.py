from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APIClient

from accounts.models import User, StudentProfile
from scholarships.models import Scholarship


class EligibilityTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.user = User.objects.create_user(
            email='eligibility-test@example.com',
            name='Test Student',
            password='TemporaryTest@2026!',
            role=User.RoleChoices.STUDENT
        )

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

        self.assertEqual(response.data['status'], 'not_eligible')

    def test_manual_review(self):

        self.scholarship.academic_requirement = 'Minimum 7.5 CGPA'
        self.scholarship.save()

        response = self.client.get(self.url)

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