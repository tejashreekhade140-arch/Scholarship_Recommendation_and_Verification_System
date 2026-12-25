from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APIClient

from accounts.models import User, StudentProfile
from scholarships.models import Scholarship, ScholarshipVerification
from recommendations.models import Recommendation
from reminders.models import DeadlineReminder


class StudentDashboardTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.student = User.objects.create_user(
            email='dashboard-student@example.com',
            name='Test Student',
            password='TemporaryStudent@2026!',
            role=User.RoleChoices.STUDENT
        )

        cls.other_student = User.objects.create_user(
            email='dashboard-other@example.com',
            name='Other Student',
            password='TemporaryStudent@2026!',
            role=User.RoleChoices.STUDENT
        )

        cls.admin = User.objects.create_user(
            email='dashboard-admin@example.com',
            name='Test Admin',
            password='TemporaryAdmin@2026!',
            role='Admin'
        )

        profile_data = {
            'dob': date(2003, 1, 1),
            'course': 'MCA',
            'category': 'SC',
            'family_income': Decimal('200000'),
            'domicile_state': 'Maharashtra',
            'academic_score': Decimal('70')
        }

        cls.profile = StudentProfile.objects.create(
            user=cls.student,
            **profile_data
        )

        cls.other_profile = StudentProfile.objects.create(
            user=cls.other_student,
            **profile_data
        )

        cls.scholarship = Scholarship.objects.create(
            scholarship_name='Dashboard Test Scholarship',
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
            verified_at=timezone.now()
        )

    def setUp(self):

        self.client = APIClient()
        self.client.force_authenticate(user=self.student)

        self.url = reverse('student-dashboard')

        self.save_url = reverse(
            'saved-scholarship-detail',
            args=[self.scholarship.pk]
        )

    def test_dashboard_statistics(self):

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data['stats']['recommended'], 1
        )

        self.assertEqual(
            response.data['stats']['eligible'], 1
        )

    def test_profile_strength(self):

        response = self.client.get(self.url)

        self.assertEqual(
            response.data['profile_strength']['percentage'],
            100
        )

        self.assertTrue(
            response.data['profile_strength']['is_complete']
        )

    def test_saved_scholarship_statistics(self):

        response = self.client.post(self.save_url)

        self.assertEqual(response.status_code, 200)

        response = self.client.get(self.url)

        self.assertEqual(
            response.data['stats']['saved'], 1
        )

        self.assertEqual(
            response.data['stats']['upcoming_deadlines'], 1
        )

        self.assertEqual(
            len(response.data['reminders']), 2
        )

    def test_missing_student_profile(self):

        self.other_profile.delete()

        self.client.force_authenticate(
            user=self.other_student
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data['profile'])

        self.assertEqual(
            response.data['profile_strength']['percentage'],
            0
        )

    def test_data_isolation(self):

        self.client.post(self.save_url)

        self.client.force_authenticate(
            user=self.other_student
        )

        response = self.client.get(self.url)

        self.assertEqual(
            response.data['stats']['saved'], 0
        )

        self.assertEqual(
            len(response.data['reminders']), 0
        )

    def test_unauthorized_access(self):

        self.client.force_authenticate(user=None)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 401)

    def test_admin_access_denied(self):

        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_top_three_recommendations(self):

        for number in range(4):

            scholarship = Scholarship.objects.create(
                scholarship_name=f'Test Scholarship {number}',
                provider_name='Test Provider',
                applicable_category='SC',
                scholarship_status='Active',
                deadline=timezone.localdate() + timedelta(days=30),
                income_limit=Decimal('300000'),
                eligible_course='MCA',
                academic_requirement='Minimum 65 percent'
            )

            ScholarshipVerification.objects.create(
                scholarship=scholarship,
                user=self.admin,
                verification_status='Verified',
                source_url='https://example.com/scholarship',
                verified_at=timezone.now()
            )

        response = self.client.get(self.url)

        self.assertEqual(
            response.data['stats']['recommended'], 5
        )

        self.assertEqual(
            len(response.data['top_recommendations']), 3
        )

    def test_needs_review(self):

        self.scholarship.academic_requirement = (
            'Manual document review required'
        )

        self.scholarship.save()

        response = self.client.get(self.url)

        self.assertEqual(
            response.data['stats']['needs_review'], 1
        )

    def test_expired_deadlines_excluded(self):

        self.client.post(self.save_url)

        self.scholarship.deadline = (
            timezone.localdate() - timedelta(days=1)
        )

        self.scholarship.save()

        response = self.client.get(self.url)

        self.assertEqual(
            response.data['stats']['upcoming_deadlines'], 0
        )

        self.assertEqual(
            len(response.data['reminders']), 0
        )

    def test_rejected_scholarship_excluded(self):

        self.client.post(self.save_url)

        ScholarshipVerification.objects.create(
            scholarship=self.scholarship,
            user=self.admin,
            verification_status='Rejected',
            remarks='Test rejection'
        )

        response = self.client.get(self.url)

        self.assertEqual(
            response.data['stats']['recommended'], 0
        )

        self.assertEqual(
            response.data['stats']['upcoming_deadlines'], 0
        )

    def test_dashboard_does_not_write_records(self):

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            Recommendation.objects.count(), 0
        )

        self.assertEqual(
            DeadlineReminder.objects.count(), 0
        )