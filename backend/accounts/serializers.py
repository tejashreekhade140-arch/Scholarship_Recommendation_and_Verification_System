
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from .models import User, StudentProfile


class UserSerializer(serializers.ModelSerializer):
    """Serializer for returning safe user details."""

    has_profile = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['user_id', 'name', 'email', 'role', 'has_profile']
        read_only_fields = ['user_id', 'role', 'has_profile']

    def get_has_profile(self, obj):
        return hasattr(obj, 'student_profile')


class RegisterSerializer(serializers.ModelSerializer):
    """Serializer for Student Registration."""

    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'}
    )

    confirm_password = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'}
    )

    class Meta:
        model = User
        fields = ['user_id', 'name', 'email', 'password', 'confirm_password']
        read_only_fields = ['user_id']

    def validate_email(self, value):
        normalized = value.strip().lower()

        if User.objects.filter(email=normalized).exists():
            raise serializers.ValidationError(
                'A user with this email already exists.'
            )

        return normalized

    def validate(self, attrs):
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError({
                'confirm_password': 'Passwords do not match.'
            })

        return attrs

    def create(self, validated_data):
        validated_data.pop('confirm_password')

        user = User.objects.create_user(
            email=validated_data['email'],
            name=validated_data['name'].strip(),
            password=validated_data['password'],
            role=User.RoleChoices.STUDENT
        )

        return user


class LoginSerializer(serializers.Serializer):
    """Serializer for Student & Admin Login."""

    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True)

    def validate(self, attrs):
        email = attrs.get('email', '').strip().lower()
        password = attrs.get('password', '')

        user = authenticate(
            request=self.context.get('request'),
            email=email,
            password=password
        )

        if not user:
            raise serializers.ValidationError(
                'Invalid email or password.'
            )

        if not user.is_active:
            raise serializers.ValidationError(
                'This account is inactive. Please contact support.'
            )

        attrs['user'] = user
        return attrs


class StudentProfileSerializer(serializers.ModelSerializer):
    """Serializer for creating, viewing and updating student profiles."""

    user = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = StudentProfile
        fields = [
            'student_id',
            'user',
            'dob',
            'course',
            'specialization',
            'category',
            'family_income',
            'domicile_state',
            'academic_score'
        ]

        read_only_fields = ['student_id', 'user']

    def validate_academic_score(self, value):
        if not 0 <= value <= 100:
            raise serializers.ValidationError(
                'Academic score must be between 0 and 100.'
            )

        return value


    def validate_family_income(self, value):
        if value < 0:
            raise serializers.ValidationError(
                'Family income cannot be negative.'
            )

        return value
        
class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)

    def validate_email(self, value):
        return value.strip().lower()


class VerifyOTPSerializer(ForgotPasswordSerializer):
    otp = serializers.RegexField(
        regex=r'\A[0-9]{6}\Z',
        required=True,
        write_only=True
    )


class ResetPasswordSerializer(ForgotPasswordSerializer):
    reset_token = serializers.CharField(
        required=True,
        write_only=True,
        max_length=128
    )

    new_password = serializers.CharField(
        required=True,
        write_only=True,
        trim_whitespace=False,
        validators=[validate_password]
    )

    confirm_password = serializers.CharField(
        required=True,
        write_only=True,
        trim_whitespace=False
    )

    def validate(self, attrs):
        if attrs['new_password'] != attrs['confirm_password']:
            raise serializers.ValidationError({
                'confirm_password': 'Passwords do not match.'
            })

        return attrs