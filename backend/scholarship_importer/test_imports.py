from datetime import timedelta
from decimal import Decimal

from django.contrib.admin import AdminSite
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APIClient

from accounts.models import User
from scholarships.models import Scholarship

from .admin import PendingScholarshipAdmin
from .models import PendingScholarship


class ScholarshipImportTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.admin = User.objects.create_user(
            email='import-admin@example.com',
            name='Test Admin',
            password='TemporaryAdmin@2026!',
            role=User.RoleChoices.ADMIN
        )

        cls.admin.is_staff = True
        cls.admin.save(update_fields=['is_staff'])

        cls.student = User.objects.create_user(
            email='import-student@example.com',
            name='Test Student',
            password='TemporaryStudent@2026!',
            role=User.RoleChoices.STUDENT
        )

        cls.deadline = timezone.localdate() + timedelta(days=30)

        common = {
            'source_name': 'Test Source',
            'source_url': 'https://example.com/scholarships',
            'provider_name': 'Test Provider',
            'applicable_category': 'SC',
            'deadline': cls.deadline,
            'scholarship_status': 'Active',
            'amount': Decimal('30000'),
            'income_limit': Decimal('300000'),
            'eligible_course': 'MCA',
            'academic_requirement': 'Minimum 65 percent',
            'raw_data': {'original': 'Test data'}
        }

        cls.first = PendingScholarship.objects.create(
            scholarship_name='Test Scholarship One',
            **common
        )

        cls.second = PendingScholarship.objects.create(
            scholarship_name='Test Scholarship Two',
            **common
        )

        cls.approved = PendingScholarship.objects.create(
            scholarship_name='Previously Approved Scholarship',
            review_status='Approved',
            reviewed_by=cls.admin,
            reviewed_at=timezone.now(),
            **common
        )

        cls.rejected = PendingScholarship.objects.create(
            scholarship_name='Previously Rejected Scholarship',
            review_status='Rejected',
            reviewed_by=cls.admin,
            reviewed_at=timezone.now(),
            **common
        )

    def setUp(self):

        self.client = APIClient()

        self.client.force_authenticate(user=self.admin)

        self.list_url = reverse('admin-import-list')

        self.detail_url = reverse(
            'admin-import-detail',
            args=[self.first.pk]
        )

        self.approve_url = reverse(
            'admin-import-approve',
            args=[self.first.pk]
        )

        self.reject_url = reverse(
            'admin-import-reject',
            args=[self.first.pk]
        )

    def test_pending_list(self):

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 2)

        for item in response.data['results']:

            self.assertEqual(
                item['review_status'], 'Pending'
            )

    def test_status_filters(self):

        for review_status, expected in [
            ('Pending', 2),
            ('Approved', 1),
            ('Rejected', 1),
            ('all', 4)
        ]:

            response = self.client.get(
                self.list_url,
                {'status': review_status}
            )

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data['count'], expected)

        response = self.client.get(
            self.list_url,
            {'status': 'invalid'}
        )

        self.assertEqual(response.status_code, 400)

    def test_search(self):

        response = self.client.get(
            self.list_url,
            {'search': 'Scholarship One'}
        )

        self.assertEqual(response.data['count'], 1)

    def test_pagination(self):

        response = self.client.get(
            self.list_url,
            {'page_size': 1}
        )

        self.assertEqual(response.data['count'], 2)
        self.assertEqual(len(response.data['results']), 1)
        self.assertIsNotNone(response.data['next'])

    def test_import_details(self):

        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data['pending_id'],
            self.first.pk
        )

        self.assertEqual(
            response.data['raw_data'],
            {'original': 'Test data'}
        )

    def test_update_pending_details(self):

        response = self.client.patch(
            self.detail_url,
            {
                'amount': '35000.00',
                'applicable_category': 'OBC'
            },
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        self.first.refresh_from_db()

        self.assertEqual(
            self.first.amount,
            Decimal('35000.00')
        )

        self.assertEqual(
            self.first.applicable_category,
            'OBC'
        )

    def test_invalid_amount(self):

        response = self.client.patch(
            self.detail_url,
            {'amount': '-100'},
            format='json'
        )

        self.assertEqual(response.status_code, 400)

    def test_protected_fields(self):

        response = self.client.patch(
            self.detail_url,
            {
                'review_status': 'Approved',
                'source_name': 'Changed Source',
                'raw_data': {'changed': True}
            },
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        self.first.refresh_from_db()

        self.assertEqual(
            self.first.review_status, 'Pending'
        )

        self.assertEqual(
            self.first.source_name, 'Test Source'
        )

        self.assertEqual(
            self.first.raw_data,
            {'original': 'Test data'}
        )

    def test_approve_scholarship(self):

        response = self.client.post(self.approve_url)

        self.assertEqual(response.status_code, 200)

        self.first.refresh_from_db()

        self.assertEqual(
            self.first.review_status, 'Approved'
        )

        self.assertEqual(
            self.first.reviewed_by_id, self.admin.pk
        )

        self.assertIsNotNone(self.first.reviewed_at)

        self.assertIsNotNone(
            self.first.approved_scholarship_id
        )

        scholarship = self.first.approved_scholarship

        self.assertEqual(
            scholarship.scholarship_name,
            self.first.scholarship_name
        )

        self.assertEqual(
            scholarship.amount,
            self.first.amount
        )

        self.assertFalse(
            scholarship.verifications.exists()
        )

    def test_existing_scholarship_reused(self):

        existing = Scholarship.objects.create(
            scholarship_name=self.first.scholarship_name,
            provider_name=self.first.provider_name,
            applicable_category='SC',
            deadline=self.deadline
        )

        response = self.client.post(self.approve_url)

        self.assertEqual(response.status_code, 200)

        self.first.refresh_from_db()

        self.assertEqual(
            self.first.approved_scholarship_id,
            existing.pk
        )

        self.assertEqual(
            Scholarship.objects.filter(
                scholarship_name=self.first.scholarship_name,
                provider_name=self.first.provider_name
            ).count(),
            1
        )

    def test_missing_required_details(self):

        self.first.deadline = None
        self.first.save(update_fields=['deadline'])

        response = self.client.post(self.approve_url)

        self.assertEqual(response.status_code, 400)

        self.first.deadline = self.deadline
        self.first.applicable_category = ''

        self.first.save(update_fields=[
            'deadline',
            'applicable_category'
        ])

        response = self.client.post(self.approve_url)

        self.assertEqual(response.status_code, 400)

        self.first.refresh_from_db()

        self.assertEqual(
            self.first.review_status, 'Pending'
        )

        self.assertFalse(
            Scholarship.objects.filter(
                scholarship_name=self.first.scholarship_name
            ).exists()
        )

    def test_reject_scholarship(self):

        response = self.client.post(self.reject_url)

        self.assertEqual(response.status_code, 200)

        self.first.refresh_from_db()

        self.assertEqual(
            self.first.review_status, 'Rejected'
        )

        self.assertEqual(
            self.first.reviewed_by_id, self.admin.pk
        )

        self.assertIsNotNone(self.first.reviewed_at)

        self.assertIsNone(
            self.first.approved_scholarship_id
        )

        self.assertFalse(
            Scholarship.objects.filter(
                scholarship_name=self.first.scholarship_name
            ).exists()
        )

    def test_reviewed_record_protected(self):

        response = self.client.post(self.approve_url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            self.client.post(self.approve_url).status_code,
            400
        )

        self.assertEqual(
            self.client.post(self.reject_url).status_code,
            400
        )

        response = self.client.patch(
            self.detail_url,
            {'amount': '50000.00'},
            format='json'
        )

        self.assertEqual(response.status_code, 400)

    def test_missing_record(self):

        for url_name in [
            'admin-import-detail',
            'admin-import-approve',
            'admin-import-reject'
        ]:

            url = reverse(url_name, args=[999999])

            if url_name == 'admin-import-detail':
                response = self.client.get(url)

            else:
                response = self.client.post(url)

            self.assertEqual(response.status_code, 404)

    def test_unauthorized_access(self):

        self.client.force_authenticate(user=None)

        self.assertEqual(
            self.client.get(self.list_url).status_code,
            401
        )

        self.assertEqual(
            self.client.post(self.approve_url).status_code,
            401
        )

        self.assertEqual(
            self.client.post(self.reject_url).status_code,
            401
        )

    def test_student_access_denied(self):

        self.client.force_authenticate(user=self.student)

        self.assertEqual(
            self.client.get(self.list_url).status_code,
            403
        )

        self.assertEqual(
            self.client.patch(
                self.detail_url,
                {'amount': '50000'},
                format='json'
            ).status_code,
            403
        )

        self.assertEqual(
            self.client.post(self.approve_url).status_code,
            403
        )

        self.assertEqual(
            self.client.post(self.reject_url).status_code,
            403
        )

    def test_django_admin_readonly_fields(self):

        admin_view = PendingScholarshipAdmin(
            PendingScholarship,
            AdminSite()
        )

        pending_fields = admin_view.get_readonly_fields(
            None,
            self.first
        )

        self.assertIn('review_status', pending_fields)

        self.assertNotIn('deadline', pending_fields)

        for record in [self.approved, self.rejected]:

            readonly_fields = admin_view.get_readonly_fields(
                None,
                record
            )

            self.assertIn('deadline', readonly_fields)
            self.assertIn('amount', readonly_fields)
            self.assertIn('review_status', readonly_fields)