from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APIClient

from accounts.models import User, StudentProfile
from scholarships.models import (
    Scholarship,
    EligibilityCriteria,
    ScholarshipVerification
)
from recommendations.models import EligibilityAnalysis


class EligibilityAnalysisTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.student = User.objects.create_user(
            email='analysis-student@example.com',
            name='Test Student',
            password='TemporaryStudent@2026!',
            role=User.RoleChoices.STUDENT
        )

        cls.other_student = User.objects.create_user(
            email='analysis-other@example.com',
            name='Other Student',
            password='TemporaryStudent@2026!',
            role=User.RoleChoices.STUDENT
        )

        cls.no_profile = User.objects.create_user(
            email='analysis-no-profile@example.com',
            name='No Profile Student',
            password='TemporaryStudent@2026!',
            role=User.RoleChoices.STUDENT
        )

        cls.admin = User.objects.create_user(
            email='analysis-admin@example.com',
            name='Test Admin',
            password='TemporaryAdmin@2026!',
            role=User.RoleChoices.ADMIN
        )

        cls.admin.is_staff = True
        cls.admin.save(update_fields=['is_staff'])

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
            scholarship_name='Analysis Test Scholarship',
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

        cls.criterion = EligibilityCriteria.objects.create(
            scholarship=cls.scholarship,
            criteria_name='Maharashtra domicile',
            criteria_type='state',
            comparison_operator='==',
            state='Maharashtra',
            is_mandatory=True
        )

    def setUp(self):

        self.client = APIClient()
        self.client.force_authenticate(user=self.student)

        self.url = reverse(
            'eligibility-analysis',
            args=[self.scholarship.pk]
        )

    def test_save_analysis(self):

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['saved_checks'], 1)

        record = EligibilityAnalysis.objects.get(
            student=self.profile,
            scholarship=self.scholarship
        )

        self.assertEqual(record.result_status, 'pass')
        self.assertEqual(record.overall_status, 'eligible')
        self.assertEqual(record.actual_value, 'Maharashtra')
        self.assertEqual(record.expected_value, 'Maharashtra')

    def test_retrieve_analysis(self):

        create_response = self.client.post(self.url)

        self.assertEqual(create_response.status_code, 200)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['saved_checks'], 1)

        self.assertEqual(
            response.data['overall_status'],
            'eligible'
        )

    def test_empty_analysis(self):

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['saved_checks'], 0)
        self.assertIsNone(response.data['overall_status'])

    def test_no_duplicates(self):

        first_response = self.client.post(self.url)
        second_response = self.client.post(self.url)

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)

        self.assertEqual(
            EligibilityAnalysis.objects.count(),
            1
        )

    def test_recalculate_after_profile_update(self):

        first_response = self.client.post(self.url)

        self.assertEqual(first_response.status_code, 200)

        self.profile.domicile_state = 'Gujarat'
        self.profile.save()

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data['status'],
            'not_eligible'
        )

        record = EligibilityAnalysis.objects.get(
            student=self.profile,
            scholarship=self.scholarship
        )

        self.assertEqual(record.result_status, 'fail')
        self.assertEqual(record.actual_value, 'Gujarat')

    def test_student_data_isolation(self):

        first_response = self.client.post(self.url)

        self.assertEqual(first_response.status_code, 200)

        self.client.force_authenticate(
            user=self.other_student
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['saved_checks'], 0)

        second_response = self.client.post(self.url)

        self.assertEqual(second_response.status_code, 200)

        self.assertEqual(
            EligibilityAnalysis.objects.count(),
            2
        )

    def test_unauthorized_access(self):

        self.client.force_authenticate(user=None)

        self.assertEqual(
            self.client.get(self.url).status_code,
            401
        )

        self.assertEqual(
            self.client.post(self.url).status_code,
            401
        )

    def test_admin_access_denied(self):

        self.client.force_authenticate(user=self.admin)

        self.assertEqual(
            self.client.get(self.url).status_code,
            403
        )

        self.assertEqual(
            self.client.post(self.url).status_code,
            403
        )

    def test_missing_student_profile(self):

        self.client.force_authenticate(user=self.no_profile)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 404)

    def test_missing_scholarship(self):

        url = reverse(
            'eligibility-analysis',
            args=[999999]
        )

        response = self.client.post(url)

        self.assertEqual(response.status_code, 404)

    def test_no_additional_criteria(self):

        self.criterion.delete()

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['saved_checks'], 0)
        self.assertEqual(response.data['status'], 'eligible')

    def test_normal_eligibility_check_does_not_save(self):

        url = reverse(
            'eligibility-check',
            args=[self.scholarship.pk]
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            EligibilityAnalysis.objects.count(),
            0
        )

    def test_unverified_scholarship(self):

        ScholarshipVerification.objects.filter(
            scholarship=self.scholarship
        ).delete()

        self.assertEqual(
            self.client.get(self.url).status_code,
            404
        )

        self.assertEqual(
            self.client.post(self.url).status_code,
            404
        )

        self.assertEqual(
            EligibilityAnalysis.objects.count(),
            0
        )

    def test_rejected_scholarship(self):

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 200)

        ScholarshipVerification.objects.create(
            scholarship=self.scholarship,
            user=self.admin,
            verification_status='Rejected',
            remarks='Test rejection'
        )

        self.assertEqual(
            self.client.get(self.url).status_code,
            404
        )

        self.assertEqual(
            self.client.post(self.url).status_code,
            404
        )

        self.assertEqual(
            EligibilityAnalysis.objects.count(),
            1
        )

    def test_inactive_scholarship(self):

        self.scholarship.scholarship_status = 'Inactive'
        self.scholarship.save()

        self.assertEqual(
            self.client.get(self.url).status_code,
            404
        )

        self.assertEqual(
            self.client.post(self.url).status_code,
            404
        )

        self.assertEqual(
            EligibilityAnalysis.objects.count(),
            0
        )

    def test_expired_scholarship(self):

        self.scholarship.deadline = (
            timezone.localdate() - timedelta(days=1)
        )

        self.scholarship.save()

        self.assertEqual(
            self.client.get(self.url).status_code,
            404
        )

        self.assertEqual(
            self.client.post(self.url).status_code,
            404
        )

        self.assertEqual(
            EligibilityAnalysis.objects.count(),
            0
        )