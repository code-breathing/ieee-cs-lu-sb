# accounts/decorators.py
from django.shortcuts import redirect
from functools import wraps


def login_required(view_func):
    """Redirect to login if user session is not set."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.session.get('user_id'):
            return redirect('accounts:login')
        return view_func(request, *args, **kwargs)
    return wrapper


def not_voted_required(view_func):
    """Redirect away if user has already voted."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        from accounts.models import User
        user_id = request.session.get('user_id')
        if user_id:
            try:
                user = User.objects.get(id=user_id)
                if user.has_voted:
                    return redirect('voting:already_voted')
            except User.DoesNotExist:
                return redirect('accounts:login')
        return view_func(request, *args, **kwargs)
    return wrapper