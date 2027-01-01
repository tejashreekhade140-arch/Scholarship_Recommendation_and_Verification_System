from django.db import models
from accounts.models import StudentProfile
from scholarships.models import Scholarship


class DeadlineReminder(models.Model):
    """
    ENTITY 7: DEADLINE_REMINDER
    Stores scholarship deadline reminders and their scheduling and delivery information.
    """

    reminder_id = models.AutoField(primary_key=True)
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        db_column='student_id',
        related_name='deadline_reminders'
    )
    scholarship = models.ForeignKey(
        Scholarship,
        on_delete=models.CASCADE,
        db_column='scholarship_id',
        related_name='deadline_reminders'
    )
    reminder_days_before = models.IntegerField()
    reminder_status = models.CharField(max_length=30, default='Active')
    created_at = models.DateTimeField(auto_now_add=True)
    message = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=30, default='Pending')
    sent_at = models.DateTimeField(null=True, blank=True)
    scheduled_at = models.DateTimeField()

    class Meta:
        db_table = 'DEADLINE_REMINDER'
        verbose_name = 'Deadline Reminder'
        verbose_name_plural = 'Deadline Reminders'

    def __str__(self):
        return f"Reminder ({self.reminder_days_before}d): {self.student.user.name} - {self.scholarship.scholarship_name}"