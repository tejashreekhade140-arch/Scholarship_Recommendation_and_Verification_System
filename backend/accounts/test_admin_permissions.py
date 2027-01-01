from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User
from scholarships.models import Scholarship


class AdminPermissionTests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        cls.admin = cls.create_user(
            'admin@example.com',
            'Admin',
            True
        )

        cls.student = cls.create_user(
            'student@example.com',
            'Student',
            False
        )

        cls.staff_student = cls.create_user(
            'staff-student@example.com',
            'Student',
            True
        )

        cls.non_staff_admin = cls.create_user(
            'non-staff-admin@example.com',
            'Admin',
            False
        )

        cls.inactive_admin = cls.create_user(
            'inactive-admin@example.com',
            'Admin',
            True
        )

        cls.scholarship = Scholarship.objects.create(
            scholarship_name='Permission Test Scholarship',
            provider_name='Test Provider',
            applicable_category='SC',
            eligible_course='MCA',
            scholarship_status='Active',
            deadline=timezone.localdate() + timedelta(days=30)
        )

    @staticmethod
    def create_user(email, role, is_staff):

        user = User(
            name='Permission Test User',
            email=email,
            role=role,
            is_staff=is_staff,
            is_active=True
        )

        user.set_password('SecureTestPassword@123')
        user.save()

        return user

    def authenticate(self, user):

        refresh = RefreshToken.for_user(user)

        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f'Bearer {str(refresh.access_token)}'
            )
        )

    def protected_endpoints(self):

        scholarship_id = self.scholarship.pk
        student_id = self.student.pk

        return [

            # Admin dashboard
            ('get', '/api/dashboard/admin/'),

            # Scholarship management
            (
                'post',
                reverse('scholarship-create')
            ),
            (
                'put',
                reverse(
                    'scholarship-update',
                    args=[scholarship_id]
                )
            ),
            (
                'patch',
                reverse(
                    'scholarship-update',
                    args=[scholarship_id]
                )
            ),
            (
                'delete',
                reverse(
                    'scholarship-delete',
                    args=[scholarship_id]
                )
            ),

            # Scholarship verification
            (
                'get',
                reverse(
                    'scholarship-verification',
                    args=[scholarship_id]
                )
            ),
            (
                'post',
                reverse(
                    'scholarship-verification',
                    args=[scholarship_id]
                )
            ),

            # Eligibility criteria management
            (
                'post',
                reverse(
                    'criteria-list-create',
                    args=[scholarship_id]
                )
            ),
            (
                'put',
                reverse(
                    'criteria-detail',
                    args=[scholarship_id, 999999]
                )
            ),
            (
                'patch',
                reverse(
                    'criteria-detail',
                    args=[scholarship_id, 999999]
                )
            ),
            (
                'delete',
                reverse(
                    'criteria-detail',
                    args=[scholarship_id, 999999]
                )
            ),

            # Required documents management
            (
                'post',
                reverse(
                    'document-list-create',
                    args=[scholarship_id]
                )
            ),
            (
                'put',
                reverse(
                    'document-detail',
                    args=[scholarship_id, 999999]
                )
            ),
            (
                'patch',
                reverse(
                    'document-detail',
                    args=[scholarship_id, 999999]
                )
            ),
            (
                'delete',
                reverse(
                    'document-detail',
                    args=[scholarship_id, 999999]
                )
            ),

            # Admin student management
            ('get', '/api/admin/students/'),
            ('get', f'/api/admin/students/{student_id}/'),
            (
                'patch',
                f'/api/admin/students/{student_id}/status/'
            ),

            # Imported scholarship management
            ('get', '/api/admin/imports/'),
            ('get', '/api/admin/imports/999999/'),
            ('patch', '/api/admin/imports/999999/'),
            ('post', '/api/admin/imports/999999/approve/'),
            ('post', '/api/admin/imports/999999/reject/'),

            # Administrative reports
            ('get', '/api/admin/reports/'),
            ('get', '/api/admin/reports/students/'),
            ('get', '/api/admin/reports/students/csv/'),
            ('get', '/api/admin/reports/students/pdf/')
        ]

    def assert_access_denied(self, expected_status):

        for method, url in self.protected_endpoints():

            with self.subTest(
                method=method,
                url=url
            ):

                request = getattr(self.client, method)

                if method == 'get':

                    response = request(url)

                else:

                    response = request(
                        url,
                        {},
                        format='json'
                    )

                self.assertEqual(
                    response.status_code,
                    expected_status,
                    f'{method.upper()} {url}'
                )

    def test_unauthenticated_access_denied(self):

        self.assert_access_denied(401)

    def test_normal_student_access_denied(self):

        self.authenticate(self.student)

        self.assert_access_denied(403)

    def test_staff_student_access_denied(self):

        self.authenticate(self.staff_student)

        self.assert_access_denied(403)

        self.assertTrue(
            Scholarship.objects.filter(
                pk=self.scholarship.pk
            ).exists()
        )

        self.student.refresh_from_db()

        self.assertTrue(self.student.is_active)

    def test_non_staff_admin_access_denied(self):

        self.authenticate(self.non_staff_admin)

        self.assert_access_denied(403)

    def test_inactive_admin_access_denied(self):

        self.authenticate(self.inactive_admin)

        self.inactive_admin.is_active = False

        self.inactive_admin.save(
            update_fields=['is_active']
        )

        self.assert_access_denied(401)

    def test_authorized_admin_read_access(self):

        self.authenticate(self.admin)

        urls = [

            '/api/dashboard/admin/',

            '/api/admin/students/',

            f'/api/admin/students/{self.student.pk}/',

            '/api/admin/imports/',

            '/api/admin/reports/',

            '/api/admin/reports/students/',

            '/api/admin/reports/students/csv/',

            '/api/admin/reports/students/pdf/',

            reverse(
                'scholarship-verification',
                args=[self.scholarship.pk]
            )
        ]

        for url in urls:

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(
                    response.status_code,
                    200
                )

    def test_staff_student_cannot_view_hidden_scholarship(self):

        self.authenticate(self.staff_student)

        urls = [

            reverse(
                'scholarship-detail',
                args=[self.scholarship.pk]
            ),

            reverse(
                'criteria-list-create',
                args=[self.scholarship.pk]
            ),

            reverse(
                'document-list-create',
                args=[self.scholarship.pk]
            )
        ]

        for url in urls:

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(
                    response.status_code,
                    404
                )

    def test_public_scholarship_list_access(self):

        response = self.client.get(
            reverse('scholarship-list')
        )

        self.assertEqual(
            response.status_code,
            200
        )

        response = self.client.get(
            reverse(
                'scholarship-detail',
                args=[self.scholarship.pk]
            )
        )

        self.assertEqual(
            response.status_code,
            404
        )

    def test_admin_can_view_unverified_scholarship(self):

        self.authenticate(self.admin)

        urls = [

            reverse(
                'scholarship-detail',
                args=[self.scholarship.pk]
            ),

            reverse(
                'criteria-list-create',
                args=[self.scholarship.pk]
            ),

            reverse(
                'document-list-create',
                args=[self.scholarship.pk]
            )
        ]

        for url in urls:

            with self.subTest(url=url):

                response = self.client.get(url)

                self.assertEqual(
                    response.status_code,
                    200
                )