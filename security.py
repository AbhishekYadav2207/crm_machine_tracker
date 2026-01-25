from flask import request, g
from datetime import datetime
import functools
from flask import session

def add_security_headers(response):
    """Add security headers to all responses"""
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
    
    # Prevent caching for authenticated pages
    if hasattr(g, 'user') and g.user.is_authenticated:
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
    
    return response

def check_session_timeout():
    """Check if session has timed out"""
    from flask_login import current_user
    
    if current_user.is_authenticated:
        # Check last activity
        last_activity = session.get('last_activity')
        if last_activity:
            last_activity_time = datetime.fromisoformat(last_activity)
            timeout_duration = 3600  # 1 hour in seconds
            
            if (datetime.utcnow() - last_activity_time).seconds > timeout_duration:
                from flask_login import logout_user
                logout_user()
                return False
        # Update last activity
        session['last_activity'] = datetime.utcnow().isoformat()
    
    return True

def no_cache(f):
    """Decorator to prevent caching of pages"""
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        from flask import make_response
        response = make_response(f(*args, **kwargs))
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        return response
    return decorated_function