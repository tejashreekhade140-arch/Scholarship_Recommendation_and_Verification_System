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
from rest_framework.exceptions import ValidationError

from accounts.models import User, StudentProfile
from scholarships.models import Scholarship, ScholarshipVerification
from recommendations.models import Recommendation

from .models import DeadlineReminder
from .services import schedule_deadline_reminders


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
            scholarship_name='Reminder Test Scholarship',
            provider_name='Test Provider',
            applicable_category='SC',
            scholarship_status='Active',
            deadline=timezone.localdate() + timedelta(days=30),
            income_limit=Decimal('300000'),
            eligible_course='MCA',
            academic_requirement='Minimum 65 percent',
            official_app_url='https://example.com/apply'
        )

        ScholarshipVerification.objects.create(
            scholarship=cls.scholarship,
            user=cls.admin,
            verification_status='Verified',
            source_url='https://example.com/scholarship',
            verified_at=timezone.now(),
            remarks='Verified test scholarship'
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

    def remove_verification(self):

        ScholarshipVerification.objects.filter(
            scholarship=self.scholarship
        ).delete()

    def change_verification(self, verification_status):

        ScholarshipVerification.objects.create(
            scholarship=self.scholarship,
            user=self.admin,
            verification_status=verification_status,
            remarks='Test verification status change'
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

            self.assertEqual(scheduled.date(), expected_date)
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
            mail.outbox[0].to,
            [self.student.email]
        )

        self.save_scholarship()
        self.run_reminder_command()

        self.assertEqual(len(mail.outbox), 1)

    def test_expired_scholarship(self):

        self.change_deadline(-1)

        response = self.client.post(self.save_url)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(DeadlineReminder.objects.count(), 0)
        self.assertEqual(Recommendation.objects.count(), 0)

    def test_rejected_scholarship(self):

        self.change_verification('Rejected')

        response = self.client.post(self.save_url)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(DeadlineReminder.objects.count(), 0)
        self.assertEqual(Recommendation.objects.count(), 0)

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
            ).count(),
            2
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
            ).count(),
            2
        )

    def test_recommendations_do_not_create_reminders(self):

        response = self.client.post(
            reverse('student-recommendations')
        )

        self.assertEqual(response.status_code, 200)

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
            ).count(),
            2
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
            ).count(),
            2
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
            ).count(),
            2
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

    def test_unverified_scholarship(self):

        self.remove_verification()

        response = self.client.post(self.save_url)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(DeadlineReminder.objects.count(), 0)
        self.assertEqual(Recommendation.objects.count(), 0)

    def test_pending_scholarship(self):

        self.change_verification('Pending')

        response = self.client.post(self.save_url)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(DeadlineReminder.objects.count(), 0)
        self.assertEqual(Recommendation.objects.count(), 0)

    def test_inactive_scholarship(self):

        self.scholarship.scholarship_status = 'Inactive'
        self.scholarship.save()

        response = self.client.post(self.save_url)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(DeadlineReminder.objects.count(), 0)
        self.assertEqual(Recommendation.objects.count(), 0)

    def test_available_saved_scholarship(self):

        self.save_scholarship()

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['total_saved'], 1)

        item = response.data['saved_scholarships'][0]

        self.assertTrue(item['is_saved'])
        self.assertTrue(item['is_available'])
        self.assertIsNone(item['availability_reason'])

        self.assertEqual(
            item['official_app_url'],
            'https://example.com/apply'
        )

    def test_unavailable_saved_scholarship_can_be_removed(self):

        self.save_scholarship()
        self.remove_verification()

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['total_saved'], 1)

        item = response.data['saved_scholarships'][0]

        self.assertTrue(item['is_saved'])
        self.assertFalse(item['is_available'])
        self.assertIsNone(item['official_app_url'])
        self.assertIsNone(item['match_score'])

        self.assertEqual(
            item['eligibility_status'],
            'unavailable'
        )

        response = self.client.delete(self.save_url)

        self.assertEqual(response.status_code, 200)

        self.assertFalse(
            Recommendation.objects.filter(
                student=self.profile,
                scholarship=self.scholarship,
                recommend_status='Saved'
            ).exists()
        )

        self.assertEqual(
            DeadlineReminder.objects.filter(
                status='Cancelled'
            ).count(),
            2
        )

    def test_hidden_scholarship_removal_denied_to_other_student(self):

        self.save_scholarship()
        self.remove_verification()

        self.client.force_authenticate(
            user=self.other_student
        )

        response = self.client.delete(self.save_url)

        self.assertEqual(response.status_code, 404)

        self.assertTrue(
            Recommendation.objects.filter(
                student=self.profile,
                scholarship=self.scholarship,
                recommend_status='Saved'
            ).exists()
        )

        self.assertEqual(
            DeadlineReminder.objects.filter(
                student=self.profile,
                status='Pending'
            ).count(),
            2
        )

    def test_rejected_reminder_not_sent(self):

        self.change_deadline(1)
        self.save_scholarship()

        self.change_verification('Rejected')
        self.run_reminder_command()

        self.assertEqual(len(mail.outbox), 0)

        reminder = DeadlineReminder.objects.get()

        self.assertEqual(reminder.status, 'Cancelled')
        self.assertIsNone(reminder.sent_at)

    def test_unverified_reminder_not_sent(self):

        self.change_deadline(1)
        self.save_scholarship()

        self.remove_verification()
        self.run_reminder_command()

        self.assertEqual(len(mail.outbox), 0)

        reminder = DeadlineReminder.objects.get()

        self.assertEqual(reminder.status, 'Cancelled')
        self.assertIsNone(reminder.sent_at)

    def test_pending_verification_reminder_not_sent(self):

        self.change_deadline(1)
        self.save_scholarship()

        self.change_verification('Pending')
        self.run_reminder_command()

        self.assertEqual(len(mail.outbox), 0)

        reminder = DeadlineReminder.objects.get()

        self.assertEqual(reminder.status, 'Cancelled')
        self.assertIsNone(reminder.sent_at)

    def test_direct_scheduling_requires_verified_scholarship(self):

        Recommendation.objects.create(
            student=self.profile,
            scholarship=self.scholarship,
            recommend_status='Saved'
        )

        self.remove_verification()

        with self.assertRaises(ValidationError):

            schedule_deadline_reminders(
                self.profile,
                self.scholarship
            )

        self.assertEqual(
            DeadlineReminder.objects.count(),
            0
        )

    def test_unavailable_reminders_hidden(self):

        self.save_scholarship()

        response = self.client.get(self.reminder_url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data['total_reminders'],
            2
        )

        self.change_verification('Pending')

        response = self.client.get(self.reminder_url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data['total_reminders'],
            0
        )

        self.assertEqual(
            DeadlineReminder.objects.count(),
            2
        )

    def test_dashboard_hides_unavailable_scholarship(self):

        self.save_scholarship()

        dashboard_url = reverse('student-dashboard')

        response = self.client.get(dashboard_url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data['stats']['saved'],
            1
        )

        self.assertEqual(
            response.data['stats']['upcoming_deadlines'],
            1
        )

        self.change_verification('Rejected')

        response = self.client.get(dashboard_url)

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data['stats']['saved'],
            1
        )

        self.assertEqual(
            response.data['stats']['upcoming_deadlines'],
            0
        )

        self.assertEqual(
            response.data['upcoming_deadlines'],
            []
        )

        self.assertEqual(
            response.data['reminders'],
            []
        )

        self.assertEqual(
            response.data['top_recommendations'],
            []
        )