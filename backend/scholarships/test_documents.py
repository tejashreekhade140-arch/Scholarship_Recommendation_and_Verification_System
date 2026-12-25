from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APIClient

from accounts.models import User

from .models import (
    Scholarship,
    RequiredDocument,
    ScholarshipVerification
)


class RequiredDocumentTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.admin = User.objects.create_user(
            email='documents-admin@example.com',
            name='Test Admin',
            password='TemporaryAdmin@2026!',
            role='Admin'
        )

        if not cls.admin.is_staff:
            cls.admin.is_staff = True
            cls.admin.save(update_fields=['is_staff'])

        cls.student = User.objects.create_user(
            email='documents-student@example.com',
            name='Test Student',
            password='TemporaryStudent@2026!',
            role=User.RoleChoices.STUDENT
        )

        common = {
            'provider_name': 'Test Provider',
            'applicable_category': 'All',
            'deadline': timezone.localdate() + timedelta(days=30),
            'scholarship_status': 'Active'
        }

        cls.scholarship = Scholarship.objects.create(
            scholarship_name='Document Test Scholarship',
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
            'document-list-create',
            args=[self.scholarship.pk]
        )

    def create_document(self):

        return RequiredDocument.objects.create(
            scholarship=self.scholarship,
            document_name='Income Certificate',
            description='Valid income certificate',
            is_mandatory=True
        )

    def detail_url(self, document):

        return reverse(
            'document-detail',
            args=[self.scholarship.pk, document.pk]
        )

    def test_admin_create(self):

        response = self.client.post(self.url, {
            'document_name': 'Income Certificate',
            'description': 'Valid income certificate'
        }, format='json')

        self.assertEqual(response.status_code, 201)
        self.assertTrue(response.data['is_mandatory'])

        self.assertEqual(
            response.data['scholarship'],
            self.scholarship.pk
        )

    def test_public_document_order(self):

        RequiredDocument.objects.create(
            scholarship=self.scholarship,
            document_name='Achievement Certificate',
            is_mandatory=False
        )

        self.create_document()

        self.client.force_authenticate(user=None)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)
        self.assertTrue(response.data[0]['is_mandatory'])
        self.assertFalse(response.data[1]['is_mandatory'])

    def test_public_document_detail(self):

        document = self.create_document()

        self.client.force_authenticate(user=None)

        response = self.client.get(
            self.detail_url(document)
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data['document_name'],
            'Income Certificate'
        )

    def test_admin_update(self):

        document = self.create_document()

        response = self.client.patch(
            self.detail_url(document),
            {'is_mandatory': False},
            format='json'
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data['is_mandatory'])

    def test_admin_delete(self):

        document = self.create_document()

        response = self.client.delete(
            self.detail_url(document)
        )

        self.assertEqual(response.status_code, 204)

        self.assertEqual(
            RequiredDocument.objects.count(), 0
        )

    def test_student_write_denied(self):

        document = self.create_document()
        url = self.detail_url(document)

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

    def test_missing_document_name(self):

        response = self.client.post(
            self.url, {}, format='json'
        )

        self.assertEqual(response.status_code, 400)

    def test_blank_document_name(self):

        response = self.client.post(self.url, {
            'document_name': '   '
        }, format='json')

        self.assertEqual(response.status_code, 400)

    def test_scholarship_scope(self):

        document = self.create_document()

        url = reverse(
            'document-detail',
            args=[
                self.other_scholarship.pk,
                document.pk
            ]
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)

    def test_missing_scholarship(self):

        url = reverse(
            'document-list-create',
            args=[999999]
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)

    def test_scholarship_cannot_be_changed(self):

        document = self.create_document()

        response = self.client.patch(
            self.detail_url(document),
            {'scholarship': self.other_scholarship.pk},
            format='json'
        )

        self.assertEqual(response.status_code, 200)

        document.refresh_from_db()

        self.assertEqual(
            document.scholarship_id,
            self.scholarship.pk
        )