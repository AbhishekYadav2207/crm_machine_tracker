from flask import flash, redirect, url_for
from flask_login import current_user
from functools import wraps

def chc_admin_required(f):
    """Decorator to restrict access to CHC admins only"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Please login to access this page.', 'warning')
            return redirect(url_for('login'))
        if current_user.role != 'CHC_ADMIN':
            flash('Access denied. CHC admin privileges required.', 'danger')
            return redirect(url_for('public.index'))
        return f(*args, **kwargs)
    return decorated_function

def govt_admin_required(f):
    """Decorator to restrict access to Govt admins only"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Please login to access this page.', 'warning')
            return redirect(url_for('login'))
        if current_user.role != 'GOVT_ADMIN':
            flash('Access denied. Government admin privileges required.', 'danger')
            return redirect(url_for('public.index'))
        return f(*args, **kwargs)
    return decorated_function

def login_required_custom(f):
    """Enhanced login required decorator with session validation"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Session expired. Please login again.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function
