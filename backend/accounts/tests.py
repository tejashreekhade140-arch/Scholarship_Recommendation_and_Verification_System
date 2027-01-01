
from datetime import date
from decimal import Decimal

from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status

from .models import User, StudentProfile


class StudentProfileAPITestCase(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.user = User.objects.create_user(
            email='student@example.com',
            name='Test Student',
            password='Test@12345',
            role=User.RoleChoices.STUDENT
        )

        self.client.force_authenticate(user=self.user)

        self.profile_data = {
            'dob': '2003-05-15',
            'course': 'MCA',
            'specialization': 'Computer Applications',
            'category': 'SC',
            'family_income': '150000.00',
            'domicile_state': 'Maharashtra',
            'academic_score': '61.63'
        }

        self.url = '/api/auth/student-profile/'

    def test_create_student_profile(self):
        response = self.client.post(
            self.url,
            self.profile_data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            StudentProfile.objects.filter(user=self.user).exists()
        )

    def test_get_student_profile(self):
        StudentProfile.objects.create(
            user=self.user,
            dob=date(2003, 5, 15),
            course='MCA',
            specialization='Computer Applications',
            category='SC',
            family_income=Decimal('150000.00'),
            domicile_state='Maharashtra',
            academic_score=Decimal('61.63')
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['course'], 'MCA')

    def test_update_student_profile(self):
        StudentProfile.objects.create(
            user=self.user,
            dob=date(2003, 5, 15),
            course='MCA',
            specialization='Computer Applications',
            category='SC',
            family_income=Decimal('150000.00'),
            domicile_state='Maharashtra',
            academic_score=Decimal('61.63')
        )

        updated_data = self.profile_data.copy()
        updated_data['family_income'] = '180000.00'
        updated_data['academic_score'] = '75.00'

        response = self.client.put(
            self.url,
            updated_data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.user.student_profile.refresh_from_db()

        self.assertEqual(
            self.user.student_profile.academic_score,
            Decimal('75.00')
        )

    def test_duplicate_profile_creation(self):
        StudentProfile.objects.create(
            user=self.user,
            dob=date(2003, 5, 15),
            course='MCA',
            specialization='Computer Applications',
            category='SC',
            family_income=Decimal('150000.00'),
            domicile_state='Maharashtra',
            academic_score=Decimal('61.63')
        )

        response = self.client.post(
            self.url,
            self.profile_data,
            format='json'
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
