from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APIClient

from accounts.models import User, StudentProfile
from scholarships.models import Scholarship, ScholarshipVerification

from .models import Recommendation


class RecommendationTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.user = User.objects.create_user(
            email='recommendation-test@example.com',
            name='Test Student',
            password='TemporaryTest@2026!',
            role=User.RoleChoices.STUDENT
        )

        cls.admin = User.objects.create_user(
            email='recommendation-admin@example.com',
            name='Test Admin',
            password='TemporaryAdmin@2026!',
            role='Admin'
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

        common = {
            'provider_name': 'Test Provider',
            'applicable_category': 'SC',
            'scholarship_status': 'Active',
            'deadline': timezone.localdate() + timedelta(days=30),
            'income_limit': Decimal('300000'),
            'eligible_course': 'MCA',
            'academic_requirement': 'Minimum 65 percent'
        }

        cls.first = Scholarship.objects.create(
            scholarship_name='Scholarship One',
            amount=Decimal('35000'),
            **common
        )

        cls.second = Scholarship.objects.create(
            scholarship_name='Scholarship Two',
            amount=Decimal('30000'),
            **common
        )

        for scholarship in [cls.first, cls.second]:

            ScholarshipVerification.objects.create(
                scholarship=scholarship,
                user=cls.admin,
                verification_status='Verified',
                source_url='https://example.com/scholarship',
                verified_at=timezone.now()
            )

    def setUp(self):

        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

        self.url = reverse('student-recommendations')

    def test_eligible_ranking(self):

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['total_recommendations'], 2)

        first = response.data['recommendations'][0]

        self.assertEqual(first['scholarship_id'], self.first.pk)
        self.assertEqual(first['ranking'], 1)
        self.assertEqual(first['match_score'], Decimal('100.00'))

    def test_ineligible_student(self):

        self.profile.category = 'OBC'
        self.profile.save()

        response = self.client.get(self.url)

        self.assertEqual(response.data['total_recommendations'], 0)

    def test_get_does_not_save(self):

        self.client.get(self.url)

        self.assertEqual(Recommendation.objects.count(), 0)

    def test_save_without_duplicates(self):

        first = self.client.post(self.url, {}, format='json')
        second = self.client.post(self.url, {}, format='json')

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)

        self.assertEqual(
            Recommendation.objects.filter(
                student=self.profile
            ).count(),
            2
        )

    def test_outdated_recommendations(self):

        self.client.post(self.url, {}, format='json')

        self.profile.category = 'OBC'
        self.profile.save()

        response = self.client.post(self.url, {}, format='json')

        self.assertEqual(response.data['total_recommendations'], 0)

        self.assertEqual(
            Recommendation.objects.filter(
                student=self.profile,
                recommend_status='Not Recommended'
            ).count(),
            2
        )

    def test_needs_review(self):

        self.first.academic_requirement = 'Minimum 7.5 CGPA'
        self.first.save()

        response = self.client.get(self.url)

        self.assertEqual(response.data['total_recommendations'], 1)
        self.assertEqual(len(response.data['needs_review']), 1)

    def test_verified_only_recommendations(self):

        ScholarshipVerification.objects.filter(
            scholarship=self.first
        ).delete()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data['total_recommendations'], 1
        )

        self.assertEqual(
            response.data['recommendations'][0]['scholarship_id'],
            self.second.pk
        )

    def test_rejected_scholarship(self):

        ScholarshipVerification.objects.create(
            scholarship=self.first,
            user=self.admin,
            verification_status='Rejected',
            remarks='Test rejection'
        )

        response = self.client.get(self.url)

        self.assertEqual(response.data['total_recommendations'], 1)

        self.assertEqual(
            response.data['recommendations'][0]['scholarship_id'],
            self.second.pk
        )

    def test_authentication_required(self):

        client = APIClient()

        self.assertEqual(client.get(self.url).status_code, 401)

        self.assertEqual(
            client.post(self.url, {}, format='json').status_code,
            401
        )

    def test_admin_access_denied(self):

        self.client.force_authenticate(user=self.admin)

        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_missing_student_profile(self):

        self.profile.delete()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)