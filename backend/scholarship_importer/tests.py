
from datetime import date

from django.test import TestCase
from django.core.exceptions import ValidationError
from rest_framework.test import APIClient

from accounts.models import User
from scholarships.models import Scholarship
from scholarship_importer.models import PendingScholarship
from scholarship_importer.services import (
    approve_pending_scholarship,
    reject_pending_scholarship,
)


class ScholarshipImporterServiceTests(TestCase):

    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="admin_test@example.com",
            name="Test Admin",
            password="TestPassword123!"
        )

        self.pending = PendingScholarship.objects.create(
            source_name="Test Source",
            source_url="https://example.com",
            scholarship_name="Test MCA Scholarship",
            provider_name="Test Provider",
            applicable_category="SC",
            scholarship_status="Active",
            amount=25000,
            deadline=date(2027, 12, 31),
            eligible_course="MCA"
        )

    def test_admin_can_approve_pending_scholarship(self):
        scholarship = approve_pending_scholarship(
            self.pending.pending_id,
            self.admin
        )

        self.pending.refresh_from_db()

        self.assertEqual(
            self.pending.review_status,
            PendingScholarship.ReviewStatus.APPROVED
        )
        self.assertEqual(
            self.pending.approved_scholarship_id,
            scholarship.scholarship_id
        )
        self.assertTrue(
            Scholarship.objects.filter(
                scholarship_id=scholarship.scholarship_id
            ).exists()
        )

    def test_admin_can_reject_pending_scholarship(self):
        result = reject_pending_scholarship(
            self.pending.pending_id,
            self.admin
        )

        self.pending.refresh_from_db()

        self.assertEqual(
            self.pending.review_status,
            PendingScholarship.ReviewStatus.REJECTED
        )
        self.assertEqual(result.reviewed_by_id, self.admin.user_id)
        self.assertIsNotNone(result.reviewed_at)

    def test_approved_scholarship_cannot_be_rejected_again(self):
        approve_pending_scholarship(
            self.pending.pending_id,
            self.admin
        )

        with self.assertRaises(ValidationError):
            reject_pending_scholarship(
                self.pending.pending_id,
                self.admin
            )

    def test_incomplete_scholarship_cannot_be_approved(self):
        self.pending.applicable_category = ""
        self.pending.save()

        with self.assertRaises(ValidationError):
            approve_pending_scholarship(
                self.pending.pending_id,
                self.admin
            )
