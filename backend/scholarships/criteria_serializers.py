from rest_framework import serializers
from .models import EligibilityCriteria


class EligibilityCriteriaSerializer(serializers.ModelSerializer):

    criteria_type = serializers.ChoiceField(
        choices=['course', 'state', 'manual']
    )

    comparison_operator = serializers.ChoiceField(
        choices=['==', '!=', 'manual']
    )

    class Meta:
        model = EligibilityCriteria

        fields = [
            'criteria_id',
            'scholarship',
            'criteria_name',
            'criteria_type',
            'comparison_operator',
            'is_mandatory',
            'course',
            'state'
        ]

        read_only_fields = [
            'criteria_id',
            'scholarship'
        ]

    def validate(self, attrs):

        criteria_type = attrs.get(
            'criteria_type',
            getattr(self.instance, 'criteria_type', None)
        )

        operator = attrs.get(
            'comparison_operator',
            getattr(self.instance, 'comparison_operator', None)
        )

        course = attrs.get(
            'course',
            getattr(self.instance, 'course', None)
        )

        state = attrs.get(
            'state',
            getattr(self.instance, 'state', None)
        )

        if criteria_type == 'course':
            if not course or state:
                raise serializers.ValidationError(
                    'A course criterion requires a course and no state.'
                )

        elif criteria_type == 'state':
            if not state or course:
                raise serializers.ValidationError(
                    'A state criterion requires a state and no course.'
                )

        elif criteria_type == 'manual':
            if course or state:
                raise serializers.ValidationError(
                    'Manual criteria must not contain course or state values.'
                )

        if criteria_type in ['course', 'state']:
            if operator not in ['==', '!=']:
                raise serializers.ValidationError({
                    'comparison_operator': 'Use == or !=.'
                })

        elif criteria_type == 'manual':
            if operator != 'manual':
                raise serializers.ValidationError({
                    'comparison_operator': 'Use manual.'
                })

        return attrs