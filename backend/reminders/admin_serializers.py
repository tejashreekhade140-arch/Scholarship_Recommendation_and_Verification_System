from rest_framework import serializers

from .models import DeadlineReminder


class AdminReminderSerializer(serializers.ModelSerializer):

    id = serializers.IntegerField(
        source='reminder_id',
        read_only=True
    )

    student = serializers.CharField(
        source='student.user.name',
        read_only=True
    )

    scholarship = serializers.CharField(
        source='scholarship.scholarship_name',
        read_only=True
    )

    deadline = serializers.DateField(
        source='scholarship.deadline',
        read_only=True
    )

    reminder = serializers.SerializerMethodField()

    method = serializers.SerializerMethodField()

    def get_reminder(self, obj):

        return f'{obj.reminder_days_before} Days Before'

    def get_method(self, obj):

        return 'Email'

    class Meta:

        model = DeadlineReminder

        fields = [

            'id',
            'student',
            'scholarship',
            'deadline',
            'reminder',
            'method',
            'status',
            'reminder_days_before',
            'reminder_status',
            'scheduled_at',
            'sent_at',
            'created_at'

        ]

        read_only_fields = fields