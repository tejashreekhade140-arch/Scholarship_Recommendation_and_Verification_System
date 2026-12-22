from rest_framework import serializers

from .models import User
from .serializers import StudentProfileSerializer


class AdminStudentListSerializer(serializers.ModelSerializer):

    has_profile = serializers.SerializerMethodField()

    class Meta:
        model = User

        fields = [
            'user_id',
            'name',
            'email',
            'role',
            'is_active',
            'has_profile'
        ]

        read_only_fields = fields

    def get_has_profile(self, obj):
        return hasattr(obj, 'student_profile')


class AdminStudentDetailSerializer(AdminStudentListSerializer):

    profile = StudentProfileSerializer(
        source='student_profile',
        read_only=True,
        allow_null=True
    )

    class Meta(AdminStudentListSerializer.Meta):

        fields = AdminStudentListSerializer.Meta.fields + [
            'profile'
        ]

        read_only_fields = fields


class AdminStudentStatusSerializer(serializers.Serializer):

    is_active = serializers.BooleanField(required=True)