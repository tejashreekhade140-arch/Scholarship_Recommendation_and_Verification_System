
from django.db import models
from django.conf import settings


class PendingScholarship(models.Model):

    class ReviewStatus(models.TextChoices):
        PENDING = 'Pending', 'Pending'
        APPROVED = 'Approved', 'Approved'
        REJECTED = 'Rejected', 'Rejected'

    pending_id = models.AutoField(primary_key=True)

    # Source website information
    source_name = models.CharField(max_length=200)
    source_url = models.URLField(max_length=500)

    # Collected scholarship details
    scholarship_name = models.CharField(max_length=200)
    provider_name = models.CharField(max_length=150)
    description = models.TextField(null=True, blank=True)
    applicable_category = models.CharField(max_length=100)
    scholarship_status = models.CharField(max_length=30, default='Active')
    amount = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    official_app_url = models.URLField(max_length=500, null=True, blank=True)
    deadline = models.DateField(null=True, blank=True)
    academic_requirement = models.TextField(null=True, blank=True)
    income_limit = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    eligible_course = models.CharField(max_length=200, null=True, blank=True)

    # Original collected data for reference
    raw_data = models.JSONField(default=dict, blank=True)

    # Admin review information
    review_status = models.CharField(
        max_length=20,
        choices=ReviewStatus.choices,
        default=ReviewStatus.PENDING
    )

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_pending_scholarships'
    )

    approved_scholarship = models.ForeignKey(
        'scholarships.Scholarship',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='imported_records'
    )

    collected_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'PENDING_SCHOLARSHIP'
        ordering = ['-collected_at']
        verbose_name = 'Pending Scholarship'
        verbose_name_plural = 'Pending Scholarships'

    def __str__(self):
        return f"{self.scholarship_name} - {self.review_status}"
