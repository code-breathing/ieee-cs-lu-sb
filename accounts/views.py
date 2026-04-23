# accounts/views.py
from django.shortcuts import render, redirect
from django.views import View
from django.contrib import messages
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.utils import timezone

from django.utils import timezone
from datetime import timedelta

from accounts.models import User
from accounts.services.otp_service import create_otp, verify_otp
from accounts.services.email_service import send_otp_email

# voting/views.py
from django.shortcuts import render
from django.http import HttpResponse

def alumni_lookup(request):
    return HttpResponse("Phase 3 coming soon! Login worked ✅")


@method_decorator(csrf_protect, name='dispatch')
class LoginView(View):
    """Step 1 — User enters email, OTP is sent."""
    template_name = 'accounts/login.html'

    def get(self, request):
        # If already logged in, redirect to voting
        if request.session.get('user_id'):
            return redirect('voting:alumni_lookup')
        return render(request, self.template_name)

    def post(self, request):
        email = request.POST.get('email', '').strip().lower()

        # Validate email format
        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, 'Please enter a valid email address.')
            return render(request, self.template_name, {'email': email})

        # Get or create user
        user, created = User.objects.get_or_create(email=email)

        # Block if already voted
        if user.has_voted:
            messages.error(
                request,
                'This email has already been used to vote. '
                'Each email can only vote once.'
            )
            return render(request, self.template_name)

        # Rate limit — prevent OTP spam (max 1 per minute)
        from accounts.models import OTPCode
        recent_otp = OTPCode.objects.filter(
            user=user,
            created_at__gte=timezone.now() - timedelta(seconds=60)
        ).exists()

        if recent_otp:
            messages.error(
                request,
                'Please wait 1 minute before requesting another OTP.'
            )
            return render(request, self.template_name, {'email': email})

        # Generate and send OTP
        plain_otp = create_otp(user)
        email_sent = send_otp_email(email, plain_otp)

        if not email_sent:
            messages.error(
                request,
                'Failed to send OTP. Please try again.'
            )
            return render(request, self.template_name, {'email': email})

        # Store email in session temporarily for verify step
        request.session['pending_email'] = email
        messages.success(request, f'OTP sent to {email}. Check your inbox.')
        return redirect('accounts:verify_otp')


@method_decorator(csrf_protect, name='dispatch')
class VerifyOTPView(View):
    """Step 2 — User enters OTP to complete login."""
    template_name = 'accounts/verify_otp.html'

    def get(self, request):
        # Must come from login page
        if not request.session.get('pending_email'):
            return redirect('accounts:login')
        return render(request, self.template_name, {
            'email': request.session['pending_email']
        })

    def post(self, request):
        email = request.session.get('pending_email')
        if not email:
            return redirect('accounts:login')

        otp_input = request.POST.get('otp', '').strip()

        # Basic format check
        if not otp_input.isdigit() or len(otp_input) != 6:
            messages.error(request, 'OTP must be a 6-digit number.')
            return render(request, self.template_name, {'email': email})

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            messages.error(request, 'Session expired. Please login again.')
            return redirect('accounts:login')

        valid, _ = verify_otp(user, otp_input)

        if not valid:
            messages.error(request, 'Invalid or expired OTP. Please try again.')
            return render(request, self.template_name, {'email': email})

        # OTP valid — log user in via session
        user.is_verified = True
        user.save(update_fields=['is_verified'])

        del request.session['pending_email']
        request.session['user_id'] = user.id
        request.session['user_email'] = user.email

        messages.success(request, 'Login successful!')
        return redirect('voting:alumni_lookup')


class LogoutView(View):
    """Clear session and redirect to login."""
    def get(self, request):
        request.session.flush()
        messages.success(request, 'You have been logged out.')
        return redirect('accounts:login')