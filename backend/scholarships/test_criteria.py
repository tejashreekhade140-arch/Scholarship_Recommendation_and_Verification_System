from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APIClient

from accounts.models import User
from eligibility.services import evaluate_eligibility

from .models import (
    Scholarship,
    EligibilityCriteria,
    ScholarshipVerification
)


class EligibilityCriteriaTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.admin = User.objects.create_user(
            email='criteria-admin@example.com',
            name='Test Admin',
            password='TemporaryAdmin@2026!',
            role='Admin'
        )

        if not cls.admin.is_staff:
            cls.admin.is_staff = True
            cls.admin.save(update_fields=['is_staff'])

        cls.student = User.objects.create_user(
            email='criteria-student@example.com',
            name='Test Student',
            password='TemporaryStudent@2026!',
            role=User.RoleChoices.STUDENT
        )

        common = {
            'provider_name': 'Test Provider',
            'applicable_category': 'SC',
            'scholarship_status': 'Active',
            'deadline': timezone.localdate() + timedelta(days=30),
            'income_limit': Decimal('300000'),
            'eligible_course': 'MCA, MBA',
            'academic_requirement': 'Minimum 65 percent'
        }

        cls.scholarship = Scholarship.objects.create(
            scholarship_name='Criteria Test Scholarship',
            **common
        )

        cls.other_scholarship = Scholarship.objects.create(
            scholarship_name='Other Test Scholarship',
            **common
        )

        for scholarship in [
            cls.scholarship,
            cls.other_scholarship
        ]:

            ScholarshipVerification.objects.create(
                scholarship=scholarship,
                user=cls.admin,
                verification_status='Verified',
                source_url='https://example.com/scholarship',
                verified_at=timezone.now()
            )

    def setUp(self):

        self.client = APIClient()
        self.client.force_authenticate(user=self.admin)

        self.url = reverse(
            'criteria-list-create',
            args=[self.scholarship.pk]
        )

    def create_criterion(self, **changes):

        data = {
            'criteria_name': 'Maharashtra domicile',
            'criteria_type': 'state',
            'comparison_operator': '==',
            'state': 'Maharashtra',
            'is_mandatory': True
        }

        data.update(changes)

        response = self.client.post(
            self.url, data, format='json'
        )

        self.assertEqual(
            response.status_code, 201, response.data
        )

        return response.data

    def evaluate(self, state='Maharashtra', course='MCA'):

        student = SimpleNamespace(
            course=course,
            category='SC',
            family_income=Decimal('200000'),
            academic_score=Decimal('70'),
            domicile_state=state
        )

        return evaluate_eligibility(student, self.scholarship)

    def test_admin_create_and_public_read(self):

        self.create_criterion()

        self.client.force_authenticate(user=None)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

    def test_admin_update_and_delete(self):

        criterion = self.create_criterion()

        url = reverse(
            'criteria-detail',
            args=[
                self.scholarship.pk,
                criterion['criteria_id']
            ]
        )

        response = self.client.patch(
            url,
            {'state': 'Gujarat'},
            format='json'
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['state'], 'Gujarat')

        response = self.client.delete(url)

        self.assertEqual(response.status_code, 204)

    def test_student_write_denied(self):

        criterion = self.create_criterion()

        url = reverse(
            'criteria-detail',
            args=[
                self.scholarship.pk,
                criterion['criteria_id']
            ]
        )

        self.client.force_authenticate(user=self.student)

        self.assertEqual(
            self.client.post(self.url, {}).status_code, 403
        )

        self.assertEqual(
            self.client.patch(url, {}).status_code, 403
        )

        self.assertEqual(
            self.client.delete(url).status_code, 403
        )

    def test_unauthorized_write(self):

        self.client.force_authenticate(user=None)

        response = self.client.post(self.url, {})

        self.assertEqual(response.status_code, 401)

    def test_scholarship_scope(self):

        criterion = self.create_criterion()

        url = reverse(
            'criteria-detail',
            args=[
                self.other_scholarship.pk,
                criterion['criteria_id']
            ]
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)

    def test_invalid_criteria(self):

        response = self.client.post(self.url, {
            'criteria_name': 'Invalid state criterion',
            'criteria_type': 'state',
            'comparison_operator': '=='
        }, format='json')

        self.assertEqual(response.status_code, 400)

        response = self.client.post(self.url, {
            'criteria_name': 'Invalid operator',
            'criteria_type': 'state',
            'comparison_operator': 'manual',
            'state': 'Maharashtra'
        }, format='json')

        self.assertEqual(response.status_code, 400)

    def test_state_match(self):

        self.create_criterion()

        result = self.evaluate('Maharashtra')

        self.assertEqual(result['status'], 'eligible')

        self.assertEqual(
            result['checks'][-1]['actual_value'],
            'Maharashtra'
        )

    def test_state_mismatch(self):

        self.create_criterion()

        result = self.evaluate('Gujarat')

        self.assertEqual(
            result['status'], 'not_eligible'
        )

    def test_course_criterion(self):

        self.create_criterion(
            criteria_name='MCA students only',
            criteria_type='course',
            state=None,
            course='MCA'
        )

        self.assertEqual(
            self.evaluate(course='MCA')['status'],
            'eligible'
        )

        self.assertEqual(
            self.evaluate(course='MBA')['status'],
            'not_eligible'
        )

    def test_not_equal_operator(self):

        self.create_criterion(
            comparison_operator='!='
        )

        self.assertEqual(
            self.evaluate('Gujarat')['status'],
            'eligible'
        )

        self.assertEqual(
            self.evaluate('Maharashtra')['status'],
            'not_eligible'
        )

    def test_optional_criterion(self):

        self.create_criterion(
            is_mandatory=False
        )

        result = self.evaluate('Gujarat')

        self.assertEqual(result['status'], 'eligible')

    def test_manual_criterion(self):

        self.create_criterion(
            criteria_name='Additional document review',
            criteria_type='manual',
            comparison_operator='manual',
            state=None
        )

        result = self.evaluate()

        self.assertEqual(result['status'], 'needs_review')