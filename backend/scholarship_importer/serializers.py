from rest_framework import serializers

from .models import PendingScholarship


class PendingScholarshipListSerializer(serializers.ModelSerializer):

    class Meta:
        model = PendingScholarship

        fields = [
            'pending_id',
            'scholarship_name',
            'provider_name',
            'source_name',
            'source_url',
            'applicable_category',
            'amount',
            'deadline',
            'review_status',
            'collected_at',
            'reviewed_at'
        ]

        read_only_fields = fields


class PendingScholarshipDetailSerializer(serializers.ModelSerializer):

    class Meta:
        model = PendingScholarship

        fields = [
            'pending_id',
            'source_name',
            'source_url',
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
            'raw_data',
            'review_status',
            'reviewed_by',
            'approved_scholarship',
            'collected_at',
            'reviewed_at'
        ]

        read_only_fields = fields


class PendingScholarshipUpdateSerializer(serializers.ModelSerializer):

    class Meta:
        model = PendingScholarship

        fields = [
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
            'eligible_course'
        ]

        extra_kwargs = {
            'amount': {'min_value': 0},
            'income_limit': {'min_value': 0}
        }