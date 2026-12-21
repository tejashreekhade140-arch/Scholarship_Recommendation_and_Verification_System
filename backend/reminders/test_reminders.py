from datetime import date, time, timedelta
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.core import mail
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APIClient

from accounts.models import User, StudentProfile
from scholarships.models import Scholarship, ScholarshipVerification
from recommendations.models import Recommendation

from .models import DeadlineReminder


@override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'
)
class ReminderTests(TestCase):

    @classmethod
    def setUpTestData(cls):

        cls.student = User.objects.create_user(
            email='reminder-student@example.com',
            name='Test Student',
            password='TemporaryStudent@2026!',
            role=User.RoleChoices.STUDENT
        )

        cls.other_student = User.objects.create_user(
            email='reminder-other@example.com',
            name='Other Student',
            password='TemporaryStudent@2026!',
            role=User.RoleChoices.STUDENT
        )

        cls.admin = User.objects.create_user(
            email='reminder-admin@example.com',
            name='Test Admin',
            password='TemporaryAdmin@2026!',
            role='Admin'
        )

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
            scholarship_name='Reminder Test Scholarship',
            provider_name='Test Provider',
            applicable_category='SC',
            scholarship_status='Active',
            deadline=timezone.localdate() + timedelta(days=30),
            income_limit=Decimal('300000'),
            eligible_course='MCA',
            academic_requirement='Minimum 65 percent'
        )

    def setUp(self):

        self.client = APIClient()
        self.client.force_authenticate(user=self.student)

        self.save_url = reverse(
            'saved-scholarship-detail',
            args=[self.scholarship.pk]
        )

        self.list_url = reverse('saved-scholarship-list')
        self.reminder_url = reverse('student-reminders')

    def save_scholarship(self):

        response = self.client.post(self.save_url)

        self.assertEqual(
            response.status_code, 200, response.data
        )

        return response

    def change_deadline(self, days):

        self.scholarship.deadline = (
            timezone.localdate() + timedelta(days=days)
        )

        self.scholarship.save(update_fields=['deadline'])

    def run_reminder_command(self, **options):

        call_command(
            'send_deadline_reminders',
            stdout=StringIO(),
            **options
        )

    def test_schedule_both_reminders(self):

        self.save_scholarship()

        reminders = DeadlineReminder.objects.all()

        self.assertEqual(reminders.count(), 2)

        for reminder in reminders:

            scheduled = timezone.localtime(
                reminder.scheduled_at
            )

            expected_date = (
                self.scholarship.deadline
                - timedelta(days=reminder.reminder_days_before)
            )

            self.assertEqual(
                scheduled.date(), expected_date
            )

            self.assertEqual(scheduled.time(), time(9, 0))

    def test_duplicate_prevention(self):

        self.save_scholarship()
        self.save_scholarship()

        self.assertEqual(
            DeadlineReminder.objects.count(), 2
        )

    def test_only_two_day_reminder(self):

        self.change_deadline(4)

        self.save_scholarship()

        reminder = DeadlineReminder.objects.get()

        self.assertEqual(
            reminder.reminder_days_before, 2
        )

    def test_late_save_sends_once(self):

        self.change_deadline(1)

        self.save_scholarship()

        self.run_reminder_command()

        reminder = DeadlineReminder.objects.get()

        self.assertEqual(reminder.status, 'Sent')
        self.assertIsNotNone(reminder.sent_at)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(
            mail.outbox[0].to, [self.student.email]
        )

        self.save_scholarship()
        self.run_reminder_command()

        self.assertEqual(len(mail.outbox), 1)

    def test_expired_scholarship(self):

        self.change_deadline(-1)

        response = self.client.post(self.save_url)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            DeadlineReminder.objects.count(), 0
        )

    def test_rejected_scholarship(self):

        ScholarshipVerification.objects.create(
            scholarship=self.scholarship,
            user=self.admin,
            verification_status='Rejected',
            remarks='Test rejection'
        )

        response = self.client.post(self.save_url)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            DeadlineReminder.objects.count(), 0
        )

    def test_unsave_cancels_reminders(self):

        self.save_scholarship()

        response = self.client.delete(self.save_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data['cancelled_reminders'], 2
        )

        self.assertEqual(
            DeadlineReminder.objects.filter(
                status='Cancelled'
            ).count(), 2
        )

        self.run_reminder_command()

        self.assertEqual(len(mail.outbox), 0)

        self.save_scholarship()

        self.assertEqual(
            DeadlineReminder.objects.count(), 2
        )

        self.assertEqual(
            DeadlineReminder.objects.filter(
                status='Pending'
            ).count(), 2
        )

    def test_recommendations_do_not_create_reminders(self):

        self.client.post(
            reverse('student-recommendations')
        )

        self.assertEqual(
            DeadlineReminder.objects.count(), 0
        )

    def test_refresh_preserves_saved_scholarship(self):

        self.save_scholarship()

        self.profile.category = 'OBC'
        self.profile.save()

        response = self.client.post(
            reverse('student-recommendations')
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            Recommendation.objects.filter(
                student=self.profile,
                scholarship=self.scholarship,
                recommend_status='Saved'
            ).exists()
        )

    def test_student_data_isolation(self):

        self.save_scholarship()

        self.client.force_authenticate(
            user=self.other_student
        )

        response = self.client.get(self.list_url)

        self.assertEqual(
            response.data['total_saved'], 0
        )

        response = self.client.get(self.reminder_url)

        self.assertEqual(
            response.data['total_reminders'], 0
        )

        self.client.delete(self.save_url)

        self.assertEqual(
            DeadlineReminder.objects.filter(
                student=self.profile,
                status='Pending'
            ).count(), 2
        )

    def test_access_permissions(self):

        self.client.force_authenticate(user=None)

        self.assertEqual(
            self.client.get(self.reminder_url).status_code,
            401
        )

        self.assertEqual(
            self.client.post(self.save_url).status_code,
            401
        )

        self.client.force_authenticate(user=self.admin)

        self.assertEqual(
            self.client.get(self.reminder_url).status_code,
            403
        )

        self.assertEqual(
            self.client.post(self.save_url).status_code,
            403
        )

    def test_future_reminders_not_sent(self):

        self.save_scholarship()

        self.run_reminder_command()

        self.assertEqual(len(mail.outbox), 0)

        self.assertEqual(
            DeadlineReminder.objects.filter(
                status='Pending'
            ).count(), 2
        )

    def test_deadline_change(self):

        self.save_scholarship()

        self.change_deadline(6)

        self.run_reminder_command()

        self.assertEqual(len(mail.outbox), 1)

        reminder = DeadlineReminder.objects.get(
            reminder_days_before=7
        )

        self.assertEqual(reminder.status, 'Sent')

        self.change_deadline(1)

        self.run_reminder_command()

        self.assertEqual(len(mail.outbox), 2)

    def test_expired_reminder_not_sent(self):

        self.save_scholarship()

        self.change_deadline(-1)

        self.run_reminder_command()

        self.assertEqual(len(mail.outbox), 0)

        self.assertEqual(
            DeadlineReminder.objects.filter(
                status='Expired'
            ).count(), 2
        )

    def test_unsaved_reminder_not_sent(self):

        self.change_deadline(1)

        self.save_scholarship()

        Recommendation.objects.filter(
            student=self.profile,
            scholarship=self.scholarship
        ).update(
            recommend_status='Recommended'
        )

        self.run_reminder_command()

        self.assertEqual(len(mail.outbox), 0)

        reminder = DeadlineReminder.objects.get()

        self.assertEqual(reminder.status, 'Cancelled')

    def test_failed_email_delivery(self):

        self.change_deadline(1)

        self.save_scholarship()

        with patch(
            'reminders.delivery_services.send_mail',
            return_value=0
        ):
            self.run_reminder_command()

        reminder = DeadlineReminder.objects.get()

        self.assertEqual(reminder.status, 'Failed')
        self.assertIsNone(reminder.sent_at)

    def test_dry_run(self):

        self.change_deadline(1)

        self.save_scholarship()

        self.run_reminder_command(dry_run=True)

        self.assertEqual(len(mail.outbox), 0)

        reminder = DeadlineReminder.objects.get()

        self.assertEqual(reminder.status, 'Pending')