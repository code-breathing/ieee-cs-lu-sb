# accounts/services/otp_service.py
import random
import hashlib
from django.utils import timezone
from datetime import timedelta


def generate_otp():
    """Generate a secure 6-digit OTP."""
    return str(random.SystemRandom().randint(100000, 999999))


def hash_otp(code):
    """Hash OTP before storing in DB."""
    return hashlib.sha256(code.encode()).hexdigest()


def create_otp(user):
    """
    Invalidate old OTPs, create and return a new one.
    Returns the plain OTP (only time it's available in plain text).
    """
    from accounts.models import OTPCode

    # Invalidate all previous unused OTPs for this user
    OTPCode.objects.filter(user=user, is_used=False).update(is_used=True)

    plain_otp = generate_otp()
    OTPCode.objects.create(
        user=user,
        code=hash_otp(plain_otp),
        expires_at=timezone.now() + timedelta(minutes=5)
    )
    return plain_otp


def verify_otp(user, plain_code):
    """
    Check if submitted OTP is valid.
    Returns (True, otp_object) or (False, None)
    """
    from accounts.models import OTPCode

    hashed = hash_otp(plain_code)
    try:
        otp = OTPCode.objects.filter(
            user=user,
            code=hashed,
            is_used=False
        ).latest('created_at')
    except OTPCode.DoesNotExist:
        return False, None

    if not otp.is_valid():
        return False, None

    # Mark as used immediately to prevent reuse
    otp.is_used = True
    otp.save(update_fields=['is_used'])
    return True, otp