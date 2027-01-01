
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from datetime import date

from accounts.models import User
from scholarships.models import Scholarship


class ScholarshipAPITestCase(TestCase):

    def setUp(self):
        self.client = APIClient()

        # Create Admin user
        self.admin = User.objects.create_superuser(
            email="admin_test@example.com",
            name="Test Admin",
            password="TestAdmin@123"
        )

        self.client.force_authenticate(user=self.admin)

        # Create a test scholarship
        self.scholarship = Scholarship.objects.create(
            scholarship_name="Test Scholarship",
            provider_name="Test Provider",
            description="Scholarship for API testing",
            applicable_category="SC",
            scholarship_status="Active",
            amount=10000,
            official_app_url="https://example.com",
            deadline=date(2027, 12, 31),
            academic_requirement="Minimum 50 percent",
            income_limit=200000,
            eligible_course="MCA"
        )

    def test_list_scholarships(self):
        response = self.client.get(
            reverse('scholarship-list')
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_get_scholarship_details(self):
        response = self.client.get(
            reverse(
                'scholarship-detail',
                kwargs={'scholarship_id': self.scholarship.scholarship_id}
            )
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_scholarship(self):
        data = {
            "scholarship_name": "New Test Scholarship",
            "provider_name": "Testing Organization",
            "description": "Testing create API",
            "applicable_category": "SC",
            "scholarship_status": "Active",
            "amount": "15000.00",
            "official_app_url": "https://example.com/new",
            "deadline": "2027-12-31",
            "academic_requirement": "Minimum 60 percent",
            "income_limit": "250000.00",
            "eligible_course": "MCA"
        }

        response = self.client.post(
            reverse('scholarship-create'),
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_update_scholarship(self):
        data = {
            "scholarship_name": "Updated Test Scholarship",
            "provider_name": "Updated Provider",
            "description": "Updated description",
            "applicable_category": "SC",
            "scholarship_status": "Active",
            "amount": "20000.00",
            "official_app_url": "https://example.com/updated",
            "deadline": "2027-12-31",
            "academic_requirement": "Minimum 60 percent",
            "income_limit": "300000.00",
            "eligible_course": "MCA"
        }

        response = self.client.put(
            reverse(
                'scholarship-update',
                kwargs={'scholarship_id': self.scholarship.scholarship_id}
            ),
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_delete_scholarship(self):
        response = self.client.delete(
            reverse(
                'scholarship-delete',
                kwargs={'scholarship_id': self.scholarship.scholarship_id}
            )
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        self.assertFalse(
            Scholarship.objects.filter(
                scholarship_id=self.scholarship.scholarship_id
            ).exists()
        )

    def test_student_cannot_create_scholarship(self):
        student = User.objects.create_user(
            email="student_test@example.com",
            name="Test Student",
            password="Student@123",
            role="Student"
        )

        self.client.force_authenticate(user=student)

        data = {
            "scholarship_name": "Unauthorized Scholarship",
            "provider_name": "Test Provider",
            "applicable_category": "SC",
            "scholarship_status": "Active",
            "amount": "10000.00",
            "official_app_url": "https://example.com",
            "deadline": "2027-12-31",
            "eligible_course": "MCA"
        }

        response = self.client.post(
            reverse('scholarship-create'),
            data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
