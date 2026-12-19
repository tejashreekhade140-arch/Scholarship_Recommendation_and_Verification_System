from rest_framework import serializers
from .models import Scholarship, ScholarshipVerification


class ScholarshipSerializer(serializers.ModelSerializer):

    verification_status = serializers.SerializerMethodField()

    def get_verification_status(self, obj):
        latest = max(
            obj.verifications.all(),
            key=lambda item: (item.created_at, item.pk),
            default=None
        )

        return latest.verification_status if latest else 'Unverified'

    class Meta:
        model = Scholarship
        fields = [
            'scholarship_id',
            'scholarship_name',
            'provider_name',
            'description',
            'applicable_category',
            'scholarship_status',
            'verification_status',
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
            'verification_status',
            'created_at',
            'updated_at'
        ]


class ScholarshipVerificationSerializer(serializers.ModelSerializer):

    verification_status = serializers.ChoiceField(
        choices=ScholarshipVerification.VerificationStatus.choices,
        required=True
    )

    class Meta:
        model = ScholarshipVerification
        fields = [
            'verification_id',
            'scholarship',
            'user',
            'verification_status',
            'source_url',
            'verified_at',
            'remarks',
            'created_at',
            'updated_at'
        ]

        read_only_fields = [
            'verification_id',
            'scholarship',
            'user',
            'verified_at',
            'created_at',
            'updated_at'
        ]

    def validate(self, attrs):
        status = attrs.get('verification_status')

        if status == 'Verified' and not attrs.get('source_url'):
            raise serializers.ValidationError({
                'source_url': 'Official source URL is required.'
            })

        if status == 'Rejected' and not attrs.get('remarks'):
            raise serializers.ValidationError({
                'remarks': 'Please provide a rejection reason.'
            })

        return attrs