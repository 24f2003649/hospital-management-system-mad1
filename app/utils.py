from functools import wraps
from flask import redirect, url_for, request, flash
from flask_login import current_user, login_required

def role_required(required_role):
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapped_view(*args, **kwargs):
            if current_user.role != required_role:
                flash('Not allowed for your role.')
                return redirect(url_for('main.home', next=request.url))
            return view_func(*args, **kwargs)
        return wrapped_view
    return decorator
