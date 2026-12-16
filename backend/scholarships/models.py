from django.db import models
from django.conf import settings


class Scholarship(models.Model):
    """
    ENTITY 3: SCHOLARSHIP
    Stores scholarship information, financial benefits, baseline requirements, and deadlines.
    """

    scholarship_id = models.AutoField(primary_key=True)
    scholarship_name = models.CharField(max_length=200)
    provider_name = models.CharField(max_length=150)
    description = models.TextField(null=True, blank=True)
    applicable_category = models.CharField(max_length=100)
    scholarship_status = models.CharField(max_length=30, default='Active')
    amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    official_app_url = models.URLField(max_length=500, null=True, blank=True)
    deadline = models.DateField()
    academic_requirement = models.TextField(null=True, blank=True)
    income_limit = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    eligible_course = models.CharField(max_length=200, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'SCHOLARSHIP'
        verbose_name = 'Scholarship'
        verbose_name_plural = 'Scholarships'

    def __str__(self):
        return f"{self.scholarship_name} ({self.provider_name})"


class ScholarshipVerification(models.Model):
    """
    ENTITY 4: SCHOLARSHIP_VERIFICATION
    Stores scholarship verification information, including verification status, source, and remarks.
    """

    class VerificationStatus(models.TextChoices):
        PENDING = 'Pending', 'Pending'
        VERIFIED = 'Verified', 'Verified'
        REJECTED = 'Rejected', 'Rejected'

    verification_id = models.AutoField(primary_key=True)
    scholarship = models.ForeignKey(
        Scholarship,
        on_delete=models.CASCADE,
        db_column='scholarship_id',
        related_name='verifications'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        db_column='user_id',
        related_name='verified_scholarships'
    )
    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING
    )
    source_url = models.URLField(max_length=500, null=True, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    remarks = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'SCHOLARSHIP_VERIFICATION'
        verbose_name = 'Scholarship Verification'
        verbose_name_plural = 'Scholarship Verifications'

    def __str__(self):
        return f"{self.scholarship.scholarship_name} - {self.verification_status}"


class EligibilityCriteria(models.Model):
    """
    ENTITY 8: ELIGIBILITY_CRITERIA
    Stores individual eligibility conditions associated with each scholarship.
    """

    criteria_id = models.AutoField(primary_key=True)
    scholarship = models.ForeignKey(
        Scholarship,
        on_delete=models.CASCADE,
        db_column='scholarship_id',
        related_name='criteria'
    )
    criteria_name = models.CharField(max_length=150)
    criteria_type = models.CharField(max_length=50)
    comparison_operator = models.CharField(max_length=10)
    is_mandatory = models.BooleanField(default=True)
    course = models.CharField(max_length=150, null=True, blank=True)
    state = models.CharField(max_length=100, null=True, blank=True)

    class Meta:
        db_table = 'ELIGIBILITY_CRITERIA'
        verbose_name = 'Eligibility Criterion'
        verbose_name_plural = 'Eligibility Criteria'

    def __str__(self):
        return f"{self.scholarship.scholarship_name} - {self.criteria_name}"


class RequiredDocument(models.Model):
    """
    ENTITY 9: REQUIRED_DOCUMENT
    Stores the list of documents required for applying to individual scholarships.
    """

    required_doc_id = models.AutoField(primary_key=True)
    scholarship = models.ForeignKey(
        Scholarship,
        on_delete=models.CASCADE,
        db_column='scholarship_id',
        related_name='required_documents'
    )
    document_name = models.CharField(max_length=150)
    description = models.TextField(null=True, blank=True)
    is_mandatory = models.BooleanField(default=True)

    class Meta:
        db_table = 'REQUIRED_DOCUMENT'
        verbose_name = 'Required Document'
        verbose_name_plural = 'Required Documents'

    def __str__(self):
        return f"{self.document_name} ({self.scholarship.scholarship_name})"