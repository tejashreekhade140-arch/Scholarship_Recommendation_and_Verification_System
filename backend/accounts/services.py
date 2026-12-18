import logging
import secrets

from datetime import timedelta
from functools import partial

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac, constant_time_compare

from rest_framework_simplejwt.token_blacklist.models import (
    OutstandingToken,
    BlacklistedToken
)

from .models import User, PasswordResetOTP


logger = logging.getLogger(__name__)

# Security configuration
OTP_EXPIRY_MINUTES = 5
RESET_TOKEN_EXPIRY_MINUTES = 10
MAX_OTP_ATTEMPTS = 5
ATTEMPT_WINDOW_MINUTES = 15
RESEND_COOLDOWN_SECONDS = 60
MAX_SENDS_PER_HOUR = 5


def generate_otp():
    return f"{secrets.randbelow(1000000):06d}"


def hash_otp(user_id, otp):
    return salted_hmac(
        "scholarspot.password.reset.otp",
        f"{user_id}:{otp}",
        algorithm="sha256"
    ).hexdigest()


def hash_reset_token(user_id, token):
    return salted_hmac(
        "scholarspot.password.reset.token",
        f"{user_id}:{token}",
        algorithm="sha256"
    ).hexdigest()


def get_locked_user(email):
    return User.objects.select_for_update().filter(
        email__iexact=email.strip(),
        is_active=True
    ).first()


def reset_attempt_window(record, now):

    if (
        record.attempt_window_started_at is None
        or now >= record.attempt_window_started_at
        + timedelta(minutes=ATTEMPT_WINDOW_MINUTES)
    ):
        record.failed_attempts = 0
        record.attempt_window_started_at = now


def send_otp_email(email, otp):

    subject = "ScholarSpot - Password Reset OTP"

    message = (
        "Hello,\n\n"
        "You requested to reset your ScholarSpot password.\n\n"
        f"Your OTP is: {otp}\n\n"
        f"This OTP expires in {OTP_EXPIRY_MINUTES} minutes.\n"
        "Do not share this OTP with anyone.\n\n"
        "If you did not request a password reset, ignore this email.\n\n"
        "Regards,\n"
        "ScholarSpot Team"
    )

    try:
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [email],
            fail_silently=False
        )

    except Exception:
        logger.warning("Password reset email delivery failed.")


@transaction.atomic
def send_password_reset_otp(email):

    user = get_locked_user(email)

    if user is None:
        return

    now = timezone.now()

    record, created = PasswordResetOTP.objects.get_or_create(
        user=user
    )

    # Check resend cooldown
    if (
        record.last_sent_at
        and now < record.last_sent_at
        + timedelta(seconds=RESEND_COOLDOWN_SECONDS)
    ):
        return

    # Reset hourly sending limit when the window expires
    if (
        record.send_window_started_at is None
        or now >= record.send_window_started_at
        + timedelta(hours=1)
    ):
        record.send_count = 0
        record.send_window_started_at = now

    if record.send_count >= MAX_SENDS_PER_HOUR:
        return

    reset_attempt_window(record, now)

    if record.failed_attempts >= MAX_OTP_ATTEMPTS:
        return

    otp = generate_otp()

    record.otp_hash = hash_otp(user.pk, otp)

    record.otp_expiry = now + timedelta(
        minutes=OTP_EXPIRY_MINUTES
    )

    record.is_used = False
    record.last_sent_at = now
    record.send_count += 1

    record.save()

    # Invalidate an older reset token
    user.reset_token = None
    user.token_used = True
    user.token_expiry = None

    user.save(update_fields=[
        "reset_token",
        "token_used",
        "token_expiry"
    ])

    # Send email only after the database transaction succeeds
    transaction.on_commit(
        partial(send_otp_email, user.email, otp)
    )


@transaction.atomic
def verify_password_reset_otp(email, otp):

    user = get_locked_user(email)

    if user is None:
        return None

    record = PasswordResetOTP.objects.filter(
        user=user
    ).first()

    now = timezone.now()

    if (
        record is None
        or record.is_used
        or not record.otp_expiry
        or now >= record.otp_expiry
    ):
        return None

    reset_attempt_window(record, now)

    if record.failed_attempts >= MAX_OTP_ATTEMPTS:
        return None

    submitted_hash = hash_otp(user.pk, otp)

    if not constant_time_compare(
        record.otp_hash,
        submitted_hash
    ):
        record.failed_attempts += 1

        if record.failed_attempts >= MAX_OTP_ATTEMPTS:
            record.is_used = True
            record.otp_hash = ""

        record.save()

        return None

    # OTP is correct. Prevent reuse.
    record.is_used = True
    record.otp_hash = ""
    record.otp_expiry = None
    record.save()

    # Generate a separate secure password reset token
    reset_token = secrets.token_urlsafe(32)

    user.reset_token = hash_reset_token(
        user.pk,
        reset_token
    )

    user.token_used = False

    user.token_expiry = now + timedelta(
        minutes=RESET_TOKEN_EXPIRY_MINUTES
    )

    user.save(update_fields=[
        "reset_token",
        "token_used",
        "token_expiry"
    ])

    return reset_token


@transaction.atomic
def reset_user_password(email, reset_token, new_password):

    user = get_locked_user(email)

    if user is None:
        return False

    now = timezone.now()

    if (
        not user.reset_token
        or user.token_used
        or not user.token_expiry
        or now >= user.token_expiry
    ):
        return False

    submitted_hash = hash_reset_token(
        user.pk,
        reset_token
    )

    if not constant_time_compare(
        user.reset_token,
        submitted_hash
    ):
        return False

    # Check password strength
    validate_password(new_password, user=user)

    # Update password securely
    user.set_password(new_password)

    user.reset_token = None
    user.token_used = True
    user.token_expiry = None

    user.save(update_fields=[
        "password",
        "reset_token",
        "token_used",
        "token_expiry"
    ])

    # Invalidate outstanding refresh tokens
    tokens = OutstandingToken.objects.filter(
        user=user,
        expires_at__gt=now
    )

    for token in tokens:
        BlacklistedToken.objects.get_or_create(
            token=token
        )

    return True