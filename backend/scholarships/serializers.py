
from rest_framework import serializers
from .models import Scholarship


class ScholarshipSerializer(serializers.ModelSerializer):

    class Meta:
        model = Scholarship
        fields = [
            'scholarship_id',
            'scholarship_name',
            'provider_name',
            'description',
            'applicable_category',
            'scholarship_status',
            'amount',
            'official_app_url',
            'deadline',
            'academic_requirement',
            'income_limit',
            'eligible_course',
            'created_at',
            'updated_at'
        ]

        read_only_fields = [
            'scholarship_id',
            'created_at',
            'updated_at'
        ]
