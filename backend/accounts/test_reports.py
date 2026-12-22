import csv

from io import StringIO
from datetime import date, timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APIClient

from accounts.models import User, StudentProfile

from scholarships.models import (
    Scholarship,
    ScholarshipVerification
)

from recommendations.models import Recommendation
from reminders.models import DeadlineReminder
from scholarship_importer.models import PendingScholarship


class AdminReportTests(TestCase):

    report_types = [
        'students',
        'scholarships',
        'verifications',
        'recommendations',
        'imports',
        'reminders'
    ]

    @classmethod
    def setUpTestData(cls):

        cls.admin = User.objects.create_user(
            email='reports-admin@example.com',
            name='Report Admin',
            password='TemporaryAdmin@2026!',
            role=User.RoleChoices.ADMIN
        )

        cls.admin.is_staff = True
        cls.admin.save(update_fields=['is_staff'])

        cls.student = User.objects.create_user(
            email='reports-student@example.com',
            name='Report Test Student',
            password='TemporaryStudent@2026!',
            role=User.RoleChoices.STUDENT
        )

        cls.inactive_student = User.objects.create_user(
            email='reports-inactive@example.com',
            name='Inactive Student',
            password='TemporaryStudent@2026!',
            role=User.RoleChoices.STUDENT
        )

        cls.inactive_student.is_active = False

        cls.inactive_student.save(
            update_fields=['is_active']
        )

        cls.profile = StudentProfile.objects.create(
            user=cls.student,
            dob=date(2003, 1, 1),
            course='MCA',
            category='SC',
            family_income=Decimal('200000'),
            domicile_state='Maharashtra',
            academic_score=Decimal('70')
        )

        today = timezone.localdate()

        common = {
            'provider_name': 'Test Provider',
            'applicable_category': 'SC',
            'scholarship_status': 'Active'
        }

        cls.open_scholarship = Scholarship.objects.create(
            scholarship_name='Open Scholarship',
            deadline=today + timedelta(days=10),
            **common
        )

        cls.rejected_scholarship = Scholarship.objects.create(
            scholarship_name='Rejected Scholarship',
            deadline=today + timedelta(days=5),
            **common
        )

        cls.expired_scholarship = Scholarship.objects.create(
            scholarship_name='Expired Scholarship',
            deadline=today - timedelta(days=1),
            **common
        )

        for scholarship, verification_status in [
            (cls.open_scholarship, 'Pending'),
            (cls.open_scholarship, 'Verified'),
            (cls.rejected_scholarship, 'Verified'),
            (cls.rejected_scholarship, 'Rejected')
        ]:

            ScholarshipVerification.objects.create(
                scholarship=scholarship,
                user=cls.admin,
                verification_status=verification_status
            )

        Recommendation.objects.create(
            student=cls.profile,
            scholarship=cls.open_scholarship,
            recommend_status='Saved'
        )

        Recommendation.objects.create(
            student=cls.profile,
            scholarship=cls.expired_scholarship,
            recommend_status='Not Recommended'
        )

        for review_status in ['Pending', 'Approved', 'Rejected']:

            PendingScholarship.objects.create(
                source_name='Test Source',
                source_url='https://example.com',
                scholarship_name=f'{review_status} Import',
                provider_name='Test Provider',
                applicable_category='All',
                review_status=review_status
            )

        DeadlineReminder.objects.create(
            student=cls.profile,
            scholarship=cls.open_scholarship,
            reminder_days_before=7,
            scheduled_at=timezone.now() + timedelta(days=3),
            reminder_status='Active',
            status='Pending'
        )

        DeadlineReminder.objects.create(
            student=cls.profile,
            scholarship=cls.open_scholarship,
            reminder_days_before=2,
            scheduled_at=timezone.now() - timedelta(days=1),
            reminder_status='Active',
            status='Sent',
            sent_at=timezone.now()
        )

    def setUp(self):

        self.client = APIClient()

        self.client.force_authenticate(user=self.admin)

    def get_report(self, report_type):

        return self.client.get(
            reverse(
                'admin-report-detail',
                args=[report_type]
            )
        )

    def get_metrics(self, report_type, section):

        response = self.get_report(report_type)

        self.assertEqual(response.status_code, 200)

        return {
            row['metric']: row['count']
            for row in response.data['rows']
            if row['section'] == section
        }

    def test_report_list(self):

        response = self.client.get(
            reverse('admin-report-list')
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['reports']), 6)

        for report in response.data['reports']:

            self.assertIn('view_url', report)
            self.assertIn('download_url', report)
            self.assertIn('pdf_url', report)

    def test_student_report(self):

        metrics = self.get_metrics(
            'students', 'Summary'
        )

        self.assertEqual(metrics['Total students'], 2)
        self.assertEqual(metrics['Active students'], 1)
        self.assertEqual(metrics['Inactive students'], 1)
        self.assertEqual(metrics['Students with profiles'], 1)
        self.assertEqual(metrics['Students without profiles'], 1)

    def test_student_grouping(self):

        courses = self.get_metrics('students', 'Course')

        categories = self.get_metrics('students', 'Category')

        states = self.get_metrics(
            'students', 'Domicile state'
        )

        self.assertEqual(courses['MCA'], 1)
        self.assertEqual(categories['SC'], 1)
        self.assertEqual(states['Maharashtra'], 1)

    def test_scholarship_report(self):

        metrics = self.get_metrics(
            'scholarships', 'Summary'
        )

        self.assertEqual(metrics['Total scholarships'], 3)
        self.assertEqual(metrics['Open scholarships'], 1)
        self.assertEqual(metrics['Expired scholarships'], 1)
        self.assertEqual(metrics['Rejected scholarships'], 1)
        self.assertEqual(metrics['Deadlines within 30 days'], 1)

    def test_latest_verification_report(self):

        metrics = self.get_metrics(
            'verifications',
            'Current verification status'
        )

        self.assertEqual(metrics['Verified'], 1)
        self.assertEqual(metrics['Rejected'], 1)
        self.assertEqual(metrics['Pending'], 0)
        self.assertEqual(metrics['Unverified'], 1)

    def test_recommendation_report(self):

        metrics = self.get_metrics(
            'recommendations',
            'Recommendation status'
        )

        self.assertEqual(metrics['Saved'], 1)
        self.assertEqual(metrics['Not Recommended'], 1)
        self.assertEqual(metrics['Recommended'], 0)

    def test_import_report(self):

        metrics = self.get_metrics(
            'imports', 'Review status'
        )

        self.assertEqual(metrics['Pending'], 1)
        self.assertEqual(metrics['Approved'], 1)
        self.assertEqual(metrics['Rejected'], 1)

    def test_reminder_report(self):

        metrics = self.get_metrics(
            'reminders', 'Delivery status'
        )

        self.assertEqual(metrics['Pending'], 1)
        self.assertEqual(metrics['Sent'], 1)
        self.assertEqual(metrics['Failed'], 0)

        intervals = self.get_metrics(
            'reminders', 'Days before deadline'
        )

        self.assertEqual(intervals['7'], 1)
        self.assertEqual(intervals['2'], 1)

    def test_all_csv_downloads(self):

        for report_type in self.report_types:

            with self.subTest(report_type=report_type):

                response = self.client.get(
                    reverse(
                        'admin-report-download',
                        args=[report_type]
                    )
                )

                self.assertEqual(response.status_code, 200)

                self.assertTrue(
                    response['Content-Type'].startswith(
                        'text/csv'
                    )
                )

                self.assertIn(
                    '.csv',
                    response['Content-Disposition']
                )

                content = response.content.decode('utf-8-sig')

                reader = csv.DictReader(StringIO(content))

                self.assertEqual(
                    reader.fieldnames,
                    ['Section', 'Metric', 'Count']
                )

                self.assertGreater(len(list(reader)), 0)

    def test_csv_matches_json_report(self):

        json_report = self.get_report('students')

        response = self.client.get(
            reverse(
                'admin-report-download',
                args=['students']
            )
        )

        reader = csv.DictReader(
            StringIO(
                response.content.decode('utf-8-sig')
            )
        )

        csv_rows = [
            {
                'section': row['Section'],
                'metric': row['Metric'],
                'count': int(row['Count'])
            }
            for row in reader
        ]

        self.assertCountEqual(
            csv_rows,
            json_report.data['rows']
        )

    def test_csv_formula_protection(self):

        PendingScholarship.objects.create(
            source_name='=1+1',
            source_url='https://example.com',
            scholarship_name='Formula Test',
            provider_name='Test Provider',
            applicable_category='All'
        )

        response = self.client.get(
            reverse(
                'admin-report-download',
                args=['imports']
            )
        )

        reader = csv.DictReader(
            StringIO(
                response.content.decode('utf-8-sig')
            )
        )

        source_labels = [
            row['Metric']
            for row in reader
            if row['Section'] == 'Source'
        ]

        self.assertIn("'=1+1", source_labels)
        self.assertNotIn('=1+1', source_labels)

    def test_all_pdf_downloads(self):

        for report_type in self.report_types:

            with self.subTest(report_type=report_type):

                response = self.client.get(
                    reverse(
                        'admin-report-pdf',
                        args=[report_type]
                    )
                )

                self.assertEqual(response.status_code, 200)

                self.assertEqual(
                    response['Content-Type'],
                    'application/pdf'
                )

                self.assertIn(
                    '.pdf',
                    response['Content-Disposition']
                )

                self.assertTrue(
                    response.content.startswith(b'%PDF-')
                )

                self.assertTrue(
                    response.content.rstrip().endswith(b'%%EOF')
                )

    def test_invalid_report(self):

        for url_name in [
            'admin-report-detail',
            'admin-report-download',
            'admin-report-pdf'
        ]:

            response = self.client.get(
                reverse(url_name, args=['invalid-report'])
            )

            self.assertEqual(response.status_code, 404)

    def test_unauthorized_access(self):

        self.client.force_authenticate(user=None)

        self.assertEqual(
            self.client.get(
                reverse('admin-report-list')
            ).status_code,
            401
        )

        for url_name in [
            'admin-report-detail',
            'admin-report-download',
            'admin-report-pdf'
        ]:

            response = self.client.get(
                reverse(url_name, args=['students'])
            )

            self.assertEqual(response.status_code, 401)

    def test_student_access_denied(self):

        self.client.force_authenticate(user=self.student)

        self.assertEqual(
            self.client.get(
                reverse('admin-report-list')
            ).status_code,
            403
        )

        for url_name in [
            'admin-report-detail',
            'admin-report-download',
            'admin-report-pdf'
        ]:

            response = self.client.get(
                reverse(url_name, args=['students'])
            )

            self.assertEqual(response.status_code, 403)