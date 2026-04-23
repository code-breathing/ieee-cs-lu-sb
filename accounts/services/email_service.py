# accounts/services/email_service.py
from django.core.mail import send_mail
from django.conf import settings


def send_otp_email(email, otp_code):
    """
    Send OTP to user's email.
    In DEBUG mode this prints to console instead of sending.
    """
    subject = 'Your Alumni Voting OTP Code'
    message = f"""
Hello,

Your one-time verification code is:

    {otp_code}

This code expires in 5 minutes.
Do not share this code with anyone.

If you did not request this, please ignore this email.

— Alumni Voting System
    """
    try:
        send_mail(
            subject=subject,
            message=message.strip(),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[email],
            fail_silently=False,
        )
        return True
    except Exception as e:
        print(f"[EMAIL ERROR] Failed to send OTP to {email}: {e}")
        return False