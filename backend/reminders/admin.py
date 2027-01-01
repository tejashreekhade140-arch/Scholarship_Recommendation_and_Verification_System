from django.contrib import admin
from .models import DeadlineReminder


@admin.register(DeadlineReminder)
class DeadlineReminderAdmin(admin.ModelAdmin):
    list_display = ('reminder_id', 'student', 'scholarship', 'reminder_days_before', 'status', 'scheduled_at', 'sent_at')
    list_filter = ('reminder_days_before', 'status', 'reminder_status')
    search_fields = ('student__user__name', 'scholarship__scholarship_name')