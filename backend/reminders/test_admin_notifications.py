from datetime import date, timedelta

from django.core import mail
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import User, StudentProfile
from scholarships.models import Scholarship

from .models import DeadlineReminder


@override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'
)
class AdminNotificationTests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        cls.admin = cls.create_user(
            'Test Admin',
            'admin@example.com',
            'Admin',
            True
        )

        cls.student_user = cls.create_user(
            'Test Student',
            'student@example.com',
            'Student',
            False
        )

        cls.other_student_user = cls.create_user(
            'Other Student',
            'other@example.com',
            'Student',
            False
        )

        cls.staff_student = cls.create_user(
            'Staff Student',
            'staff@example.com',
            'Student',
            True
        )

        cls.non_staff_admin = cls.create_user(
            'Non Staff Admin',
            'nonstaff@example.com',
            'Admin',
            False
        )

        cls.student = cls.create_profile(
            cls.student_user
        )

        cls.other_student = cls.create_profile(
            cls.other_student_user
        )

        reminder_statuses = {

            'Pending': 'Active',

            'Sent': 'Completed',

            'Failed': 'Active',

            'Cancelled': 'Cancelled',

            'Expired': 'Inactive'

        }

        for delivery_status, reminder_status in reminder_statuses.items():

            scholarship = Scholarship.objects.create(

                scholarship_name=f'MCA {delivery_status} Scholarship',

                provider_name='Test Provider',

                applicable_category='SC',

                eligible_course='MCA',

                scholarship_status='Active',

                deadline=(
                    timezone.localdate() + timedelta(days=10)
                )

            )

            DeadlineReminder.objects.create(

                student=cls.student,

                scholarship=scholarship,

                reminder_days_before=7,

                reminder_status=reminder_status,

                status=delivery_status,

                message='Test deadline reminder',

                scheduled_at=timezone.now(),

                sent_at=(
                    timezone.now()
                    if delivery_status == 'Sent'
                    else None
                )

            )

        scholarship = Scholarship.objects.create(

            scholarship_name='Other Scholarship',

            provider_name='Test Provider',

            applicable_category='SC',

            eligible_course='MCA',

            scholarship_status='Active',

            deadline=timezone.localdate() + timedelta(days=2)

        )

        DeadlineReminder.objects.create(

            student=cls.other_student,

            scholarship=scholarship,

            reminder_days_before=2,

            reminder_status='Active',

            status='Pending',

            message='Other test reminder',

            scheduled_at=timezone.now()

        )

    @staticmethod
    def create_user(name, email, role, is_staff):

        user = User(

            name=name,

            email=email,

            role=role,

            is_staff=is_staff,

            is_active=True

        )

        user.set_password('SecureTestPassword@123')

        user.save()

        return user

    @staticmethod
    def create_profile(user):

        return StudentProfile.objects.create(

            user=user,

            dob=date(2003, 1, 1),

            course='MCA',

            specialization='Computer Applications',

            category='SC',

            family_income=200000,

            domicile_state='Maharashtra',

            academic_score=75

        )

    def setUp(self):

        self.url = reverse('admin-notifications')

    def authenticate(self, user):

        token = RefreshToken.for_user(user)

        self.client.credentials(

            HTTP_AUTHORIZATION=(
                f'Bearer {str(token.access_token)}'
            )

        )

    def test_admin_notification_list(self):

        self.authenticate(self.admin)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 6)

        self.assertEqual(
            len(response.data['results']),
            6
        )

        item = response.data['results'][0]

        required_fields = [

            'id',

            'student',

            'scholarship',

            'deadline',

            'reminder',

            'method',

            'status',

            'scheduled_at',

            'sent_at'

        ]

        for field in required_fields:

            self.assertIn(field, item)

        self.assertEqual(item['method'], 'Email')

    def test_notification_statistics(self):

        self.authenticate(self.admin)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data['stats'],
            {

                'total': 6,

                'pending': 2,

                'sent': 1,

                'failed': 1,

                'cancelled': 1,

                'expired': 1

            }
        )

    def test_status_filter(self):

        self.authenticate(self.admin)

        for reminder_status, expected_count in [

            ('Pending', 2),

            ('Sent', 1),

            ('Failed', 1),

            ('Cancelled', 1),

            ('Expired', 1)

        ]:

            with self.subTest(status=reminder_status):

                response = self.client.get(
                    self.url,
                    {'status': reminder_status}
                )

                self.assertEqual(response.status_code, 200)

                self.assertEqual(
                    response.data['count'],
                    expected_count
                )

                for item in response.data['results']:

                    self.assertEqual(
                        item['status'],
                        reminder_status
                    )

                # Global statistics must remain unchanged.
                self.assertEqual(
                    response.data['stats']['total'],
                    6
                )

    def test_search_student(self):

        self.authenticate(self.admin)

        response = self.client.get(
            self.url,
            {'search': 'Test Student'}
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 5)

        for item in response.data['results']:

            self.assertEqual(
                item['student'],
                'Test Student'
            )

    def test_search_scholarship(self):

        self.authenticate(self.admin)

        response = self.client.get(
            self.url,
            {'search': 'other scholarship'}
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 1)

        self.assertEqual(
            response.data['results'][0]['scholarship'],
            'Other Scholarship'
        )

    def test_combined_search_and_status_filter(self):

        self.authenticate(self.admin)

        response = self.client.get(
            self.url,
            {
                'search': 'Test Student',
                'status': 'Sent'
            }
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 1)

        self.assertEqual(
            response.data['results'][0]['status'],
            'Sent'
        )

    def test_pagination(self):

        self.authenticate(self.admin)

        response = self.client.get(
            self.url,
            {'page_size': 2, 'page': 1}
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 6)

        self.assertEqual(
            len(response.data['results']),
            2
        )

        self.assertIsNotNone(response.data['next'])

        self.assertIsNone(response.data['previous'])

    def test_invalid_status_filter(self):

        self.authenticate(self.admin)

        response = self.client.get(
            self.url,
            {'status': 'invalid'}
        )

        self.assertEqual(response.status_code, 400)

        self.assertIn('status', response.data)

    def test_reminder_schedule(self):

        self.authenticate(self.admin)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        schedule = response.data['schedule']

        self.assertEqual(
            schedule['days_before'],
            [7, 2]
        )

        self.assertEqual(
            schedule['delivery_method'],
            'Email'
        )

        self.assertTrue(
            schedule['dashboard_available']
        )

        self.assertFalse(
            schedule['editable']
        )

    def test_unauthenticated_access_denied(self):

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 401)

    def test_student_access_denied(self):

        self.authenticate(self.student_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_staff_student_access_denied(self):

        self.authenticate(self.staff_student)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_non_staff_admin_access_denied(self):

        self.authenticate(self.non_staff_admin)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_inactive_admin_access_denied(self):

        self.authenticate(self.admin)

        self.admin.is_active = False

        self.admin.save(
            update_fields=['is_active']
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 401)

    def test_read_only_api(self):

        self.authenticate(self.admin)

        before = list(
            DeadlineReminder.objects.order_by('pk').values()
        )

        email_count = len(mail.outbox)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        after = list(
            DeadlineReminder.objects.order_by('pk').values()
        )

        self.assertEqual(before, after)

        self.assertEqual(
            len(mail.outbox),
            email_count
        )

    def test_post_method_not_allowed(self):

        self.authenticate(self.admin)

        response = self.client.post(
            self.url,
            {},
            format='json'
        )

        self.assertEqual(response.status_code, 405)

    def test_empty_notification_list(self):

        self.authenticate(self.admin)

        DeadlineReminder.objects.all().delete()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 0)

        self.assertEqual(response.data['results'], [])

        self.assertTrue(
            all(
                value == 0
                for value in response.data['stats'].values()
            )
        )