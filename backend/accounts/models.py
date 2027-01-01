from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin


class UserManager(BaseUserManager):
    """Custom manager for ScholarSpot User model using email as login identifier."""

    def create_user(self, email, name, password=None, role='Student', **extra_fields):
        if not email:
            raise ValueError('Users must have an email address.')
        if not name:
            raise ValueError('Users must have a full name.')

        email = self.normalize_email(email)
        user = self.model(
            email=email,
            name=name,
            role=role,
            **extra_fields
        )
        user.set_password(password)  # Hashes password securely using PBKDF2
        user.save(using=self._db)
        return user

    def create_superuser(self, email, name, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        return self.create_user(
            email=email,
            name=name,
            password=password,
            role='Admin',
            **extra_fields
        )


class User(AbstractBaseUser, PermissionsMixin):
    """
    ENTITY 1: USER
    Stores user registration details, login credentials, roles, and password reset info.
    """

    class RoleChoices(models.TextChoices):
        STUDENT = 'Student', 'Student'
        ADMIN = 'Admin', 'Admin'

    user_id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    email = models.EmailField(max_length=150, unique=True)
    # Maps Django's internal password field directly to MySQL column 'password_hash'
    password = models.CharField(max_length=255, db_column='password_hash')
    role = models.CharField(
        max_length=20,
        choices=RoleChoices.choices,
        default=RoleChoices.STUDENT
    )
    reset_token = models.CharField(max_length=255, null=True, blank=True)
    token_used = models.BooleanField(default=False)
    token_expiry = models.DateTimeField(null=True, blank=True)

    # Required by Django Admin & PermissionsMixin
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name']

    class Meta:
        db_table = 'USER'
        verbose_name = 'User'
        verbose_name_plural = 'Users'

    def __str__(self):
        return f"{self.name} ({self.email}) - {self.role}"


class StudentProfile(models.Model):
    """
    ENTITY 2: STUDENT_PROFILE
    Stores personal, academic, and financial information of students.
    """

    student_id = models.AutoField(primary_key=True)
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        db_column='user_id',
        related_name='student_profile'
    )
    dob = models.DateField()
    course = models.CharField(max_length=100)
    specialization = models.CharField(max_length=100, null=True, blank=True)
    category = models.CharField(max_length=50)
    family_income = models.DecimalField(max_digits=12, decimal_places=2)
    domicile_state = models.CharField(max_length=100)
    academic_score = models.DecimalField(max_digits=5, decimal_places=2)

    class Meta:
        db_table = 'STUDENT_PROFILE'
        verbose_name = 'Student Profile'
        verbose_name_plural = 'Student Profiles'

    def __str__(self):
        return f"{self.user.name} - {self.course} ({self.category})"

class PasswordResetOTP(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        db_column='user_id',
        related_name='password_reset_otp'
    )

    otp_hash = models.CharField(
        max_length=128,
        blank=True,
        default=''
    )

    otp_expiry = models.DateTimeField(
        null=True,
        blank=True
    )

    is_used = models.BooleanField(default=True)

    failed_attempts = models.PositiveSmallIntegerField(
        default=0
    )

    attempt_window_started_at = models.DateTimeField(
        null=True,
        blank=True
    )

    last_sent_at = models.DateTimeField(
        null=True,
        blank=True
    )

    send_count = models.PositiveSmallIntegerField(
        default=0
    )

    send_window_started_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'PASSWORD_RESET_OTP'
        verbose_name = 'Password Reset OTP'
        verbose_name_plural = 'Password Reset OTPs'

    def __str__(self):
        return f'Password Reset OTP - User {self.user_id}'