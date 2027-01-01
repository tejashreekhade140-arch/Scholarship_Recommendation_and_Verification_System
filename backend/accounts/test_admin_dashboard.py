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
from scholarship_importer.models import PendingScholarship


class AdminDashboardTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.admin = User.objects.create_user(
            email='dashboard-admin@example.com',
            name='Test Admin',
            password='TemporaryAdmin@2026!',
            role='Admin'
        )

        if not cls.admin.is_staff:
            cls.admin.is_staff = True
            cls.admin.save(update_fields=['is_staff'])

        cls.student = User.objects.create_user(
            email='dashboard-student@example.com',
            name='Test Student',
            password='TemporaryStudent@2026!',
            role=User.RoleChoices.STUDENT
        )

        cls.inactive_student = User.objects.create_user(
            email='inactive-student@example.com',
            name='Inactive Student',
            password='TemporaryStudent@2026!',
            role=User.RoleChoices.STUDENT
        )

        cls.inactive_student.is_active = False
        cls.inactive_student.save(update_fields=['is_active'])

        cls.profile = StudentProfile.objects.create(
            user=cls.student,
            dob=date(2003, 1, 1),
            course='MCA',
            category='SC',
            family_income=Decimal('200000'),
            domicile_state='Maharashtra',
            academic_score=Decimal('70')
        )

        today = timezone.localdate()

        common = {
            'provider_name': 'Test Provider',
            'applicable_category': 'SC',
            'scholarship_status': 'Active'
        }

        cls.open_scholarship = Scholarship.objects.create(
            scholarship_name='Open Scholarship',
            deadline=today + timedelta(days=10),
            **common
        )

        cls.rejected_scholarship = Scholarship.objects.create(
            scholarship_name='Rejected Scholarship',
            deadline=today + timedelta(days=5),
            **common
        )

        cls.expired_scholarship = Scholarship.objects.create(
            scholarship_name='Expired Scholarship',
            deadline=today - timedelta(days=1),
            **common
        )

        cls.future_scholarship = Scholarship.objects.create(
            scholarship_name='Future Scholarship',
            deadline=today + timedelta(days=60),
            **common
        )

        ScholarshipVerification.objects.create(
            scholarship=cls.open_scholarship,
            user=cls.admin,
            verification_status='Pending'
        )

        ScholarshipVerification.objects.create(
            scholarship=cls.open_scholarship,
            user=cls.admin,
            verification_status='Verified',
            source_url='https://example.com',
            verified_at=timezone.now()
        )

        ScholarshipVerification.objects.create(
            scholarship=cls.rejected_scholarship,
            user=cls.admin,
            verification_status='Verified',
            source_url='https://example.com',
            verified_at=timezone.now()
        )

        ScholarshipVerification.objects.create(
            scholarship=cls.rejected_scholarship,
            user=cls.admin,
            verification_status='Rejected',
            remarks='Test rejection'
        )

        ScholarshipVerification.objects.create(
            scholarship=cls.future_scholarship,
            user=cls.admin,
            verification_status='Pending'
        )

        for review_status in ['Pending', 'Approved', 'Rejected']:

            PendingScholarship.objects.create(
                source_name='Test Source',
                source_url='https://example.com',
                scholarship_name=f'{review_status} Import',
                provider_name='Test Provider',
                applicable_category='All',
                review_status=review_status
            )

        Recommendation.objects.create(
            student=cls.profile,
            scholarship=cls.open_scholarship,
            recommend_status='Saved'
        )

        Recommendation.objects.create(
            student=cls.profile,
            scholarship=cls.future_scholarship,
            recommend_status='Recommended'
        )

        DeadlineReminder.objects.create(
            student=cls.profile,
            scholarship=cls.open_scholarship,
            reminder_days_before=7,
            scheduled_at=timezone.now() + timedelta(days=3),
            reminder_status='Active',
            status='Pending'
        )

    def setUp(self):

        self.client = APIClient()
        self.client.force_authenticate(user=self.admin)

        self.url = reverse('admin-dashboard')

    def test_admin_access(self):

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_student_statistics(self):

        stats = self.client.get(self.url).data['stats']

        self.assertEqual(stats['total_students'], 2)
        self.assertEqual(stats['active_students'], 1)
        self.assertEqual(stats['inactive_students'], 1)
        self.assertEqual(stats['students_with_profiles'], 1)
        self.assertEqual(stats['students_without_profiles'], 1)

    def test_scholarship_statistics(self):

        stats = self.client.get(self.url).data['stats']

        self.assertEqual(stats['total_scholarships'], 4)
        self.assertEqual(stats['open_scholarships'], 2)
        self.assertEqual(stats['expired_scholarships'], 1)

    def test_latest_verification_status(self):

        result = self.client.get(
            self.url
        ).data['verification_statuses']

        self.assertEqual(result['Verified'], 1)
        self.assertEqual(result['Pending'], 1)
        self.assertEqual(result['Rejected'], 1)
        self.assertEqual(result['Unverified'], 1)

    def test_import_statistics(self):

        result = self.client.get(
            self.url
        ).data['import_statuses']

        self.assertEqual(result['Pending'], 1)
        self.assertEqual(result['Approved'], 1)
        self.assertEqual(result['Rejected'], 1)

    def test_recommendation_statistics(self):

        response = self.client.get(self.url)

        result = response.data['recommendation_statuses']

        self.assertEqual(result['Saved'], 1)
        self.assertEqual(result['Recommended'], 1)
        self.assertEqual(
            response.data['stats']['saved_scholarships'], 1
        )

    def test_reminder_statistics(self):

        stats = self.client.get(self.url).data['stats']

        self.assertEqual(stats['pending_reminders'], 1)
        self.assertEqual(stats['sent_reminders'], 0)
        self.assertEqual(stats['failed_reminders'], 0)

    def test_upcoming_deadlines(self):

        deadlines = self.client.get(
            self.url
        ).data['upcoming_deadlines']

        self.assertEqual(len(deadlines), 1)

        self.assertEqual(
            deadlines[0]['scholarship_id'],
            self.open_scholarship.pk
        )

    def test_unauthorized_access(self):

        self.client.force_authenticate(user=None)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 401)

    def test_student_access_denied(self):

        self.client.force_authenticate(user=self.student)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)