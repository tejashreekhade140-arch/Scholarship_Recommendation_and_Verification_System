from django.db import models
from accounts.models import StudentProfile
from scholarships.models import Scholarship, EligibilityCriteria


class Recommendation(models.Model):
    """
    ENTITY 5: RECOMMENDATION
    Stores scholarship recommendations generated for students based on eligibility and matching scores.
    """

    recommend_id = models.AutoField(primary_key=True)
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        db_column='student_id',
        related_name='recommendations'
    )
    scholarship = models.ForeignKey(
        Scholarship,
        on_delete=models.CASCADE,
        db_column='scholarship_id',
        related_name='recommendations'
    )
    match_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    recommended_at = models.DateTimeField(auto_now_add=True)
    ranking = models.IntegerField(null=True, blank=True)
    recommend_status = models.CharField(max_length=30, default='Recommended')
    explaination = models.TextField(null=True, blank=True)

    class Meta:
        db_table = 'RECOMMENDATION'
        verbose_name = 'Recommendation'
        verbose_name_plural = 'Recommendations'

    def __str__(self):
        return f"Rec #{self.recommend_id}: {self.student.user.name} -> {self.scholarship.scholarship_name}"


class EligibilityAnalysis(models.Model):
    """
    ENTITY 6: ELIGIBILITY_ANALYSIS
    Stores the results of eligibility checks by comparing student information with scholarship criteria.
    """

    check_id = models.AutoField(primary_key=True)
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        db_column='student_id',
        related_name='eligibility_analyses'
    )
    scholarship = models.ForeignKey(
        Scholarship,
        on_delete=models.CASCADE,
        db_column='scholarship_id',
        related_name='eligibility_analyses'
    )
    criteria = models.ForeignKey(
        EligibilityCriteria,
        on_delete=models.CASCADE,
        db_column='criteria_id',
        related_name='eligibility_analyses'
    )
    actual_value = models.CharField(max_length=255, null=True, blank=True)
    expected_value = models.CharField(max_length=255, null=True, blank=True)
    explanation = models.TextField(null=True, blank=True)
    result_status = models.CharField(max_length=30)
    overall_status = models.CharField(max_length=30)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ELIGIBILITY_ANALYSIS'
        verbose_name = 'Eligibility Analysis'
        verbose_name_plural = 'Eligibility Analyses'

    def __str__(self):
        return f"Check #{self.check_id}: {self.student.user.name} - {self.scholarship.scholarship_name} ({self.overall_status})"