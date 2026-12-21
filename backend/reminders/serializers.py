from rest_framework import serializers
from .models import DeadlineReminder


class DeadlineReminderSerializer(serializers.ModelSerializer):

    scholarship_name = serializers.CharField(
        source='scholarship.scholarship_name',
        read_only=True
    )

    deadline = serializers.DateField(
        source='scholarship.deadline',
        read_only=True
    )

    reminder_days_before = serializers.IntegerField(
    read_only=True
    )

    class Meta:
        model = DeadlineReminder

        fields = [
            'reminder_id',
            'student',
            'scholarship',
            'scholarship_name',
            'deadline',
            'reminder_days_before',
            'reminder_status',
            'message',
            'status',
            'scheduled_at',
            'sent_at',
            'created_at'
        ]

        read_only_fields = [
            'reminder_id',
            'student',
            'scholarship_name',
            'deadline',
            'reminder_status',
            'message',
            'status',
            'scheduled_at',
            'sent_at',
            'created_at'
        ]