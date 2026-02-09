from flask import request, g, session, make_response
from datetime import datetime
import functools
from flask_login import current_user, logout_user
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('security')

def add_security_headers(response):
    """Add security headers to all responses"""
    # Basic security headers
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    
    # Content Security Policy (adjust based on your needs)
    csp = (
        "default-src 'self'; "
        "script-src 'self' https://cdnjs.cloudflare.com; "
        "style-src 'self' https://cdnjs.cloudflare.com 'unsafe-inline'; "
        "img-src 'self' data: https:; "
        "font-src 'self' https://cdnjs.cloudflare.com; "
        "connect-src 'self'; "
        "frame-ancestors 'none'; "
        "form-action 'self'; "
        "base-uri 'self';"
    )
    response.headers['Content-Security-Policy'] = csp
    
    # Prevent caching for authenticated pages
    if hasattr(g, 'user') and current_user.is_authenticated:
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, private'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
    else:
        # Public pages can be cached
        response.headers['Cache-Control'] = 'public, max-age=300'
    
    return response

def check_session_timeout():
    """Check if session has timed out"""
    if current_user.is_authenticated:
        # Check last activity
        last_activity = session.get('last_activity')
        if last_activity:
            try:
                last_activity_time = datetime.fromisoformat(last_activity)
                timeout_duration = 3600  # 1 hour in seconds
                
                if (datetime.utcnow() - last_activity_time).seconds > timeout_duration:
                    logger.info(f"Session timeout for user {current_user.user_id}")
                    logout_user()
                    session.clear()
                    return False
            except (ValueError, TypeError):
                # Invalid timestamp, log out for security
                logout_user()
                session.clear()
                return False
        
        # Update last activity
        session['last_activity'] = datetime.utcnow().isoformat()
    
    return True

def no_cache(f):
    """Decorator to prevent caching of pages"""
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        response = make_response(f(*args, **kwargs))
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate, private'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        return response
    return decorated_function

def validate_input(data, rules):
    """
    Validate input data against rules
    
    Args:
        data: Dictionary of data to validate
        rules: Dictionary of validation rules
            Example: {'username': {'type': 'string', 'min': 3, 'max': 50}}
    
    Returns:
        tuple: (is_valid, errors)
    """
    errors = {}
    
    for field, rule in rules.items():
        value = data.get(field)
        
        # Check required fields
        if rule.get('required', False) and (value is None or value == ''):
            errors[field] = f"{field} is required"
            continue
        
        if value is None or value == '':
            continue
        
        # Type validation
        if 'type' in rule:
            if rule['type'] == 'string':
                if not isinstance(value, str):
                    errors[field] = f"{field} must be a string"
            elif rule['type'] == 'integer':
                try:
                    int(value)
                except ValueError:
                    errors[field] = f"{field} must be an integer"
            elif rule['type'] == 'float':
                try:
                    float(value)
                except ValueError:
                    errors[field] = f"{field} must be a number"
            elif rule['type'] == 'date':
                try:
                    datetime.strptime(value, '%Y-%m-%d')
                except ValueError:
                    errors[field] = f"{field} must be a valid date (YYYY-MM-DD)"
            elif rule['type'] == 'email':
                if '@' not in value or '.' not in value:
                    errors[field] = f"{field} must be a valid email address"
        
        # Length validation
        if 'min' in rule and len(str(value)) < rule['min']:
            errors[field] = f"{field} must be at least {rule['min']} characters"
        
        if 'max' in rule and len(str(value)) > rule['max']:
            errors[field] = f"{field} must be at most {rule['max']} characters"
        
        # Range validation for numbers
        if 'min_value' in rule:
            try:
                num = float(value)
                if num < rule['min_value']:
                    errors[field] = f"{field} must be at least {rule['min_value']}"
            except ValueError:
                pass
        
        if 'max_value' in rule:
            try:
                num = float(value)
                if num > rule['max_value']:
                    errors[field] = f"{field} must be at most {rule['max_value']}"
            except ValueError:
                pass
        
        # Pattern validation
        if 'pattern' in rule:
            import re
            if not re.match(rule['pattern'], str(value)):
                errors[field] = f"{field} format is invalid"
    
    return len(errors) == 0, errors

def sanitize_input(data):
    """Sanitize input data to prevent XSS attacks"""
    if isinstance(data, str):
        # Basic HTML escaping
        data = (data.replace('&', '&amp;')
                    .replace('<', '&lt;')
                    .replace('>', '&gt;')
                    .replace('"', '&quot;')
                    .replace("'", '&#x27;')
                    .replace('/', '&#x2F;'))
    elif isinstance(data, dict):
        data = {k: sanitize_input(v) for k, v in data.items()}
    elif isinstance(data, list):
        data = [sanitize_input(item) for item in data]
    
    return data

def log_security_event(event_type, user_id, ip_address, details):
    """Log security events for monitoring"""
    logger.info(f"SECURITY EVENT - Type: {event_type}, User: {user_id}, IP: {ip_address}, Details: {details}")
    
    # In production, you would:
    # 1. Log to a security database
    # 2. Send alerts for critical events
    # 3. Integrate with SIEM systems
    
def rate_limit_check(ip_address, endpoint, limit=100, window=3600):
    """Basic rate limiting check"""
    # In production, use Redis or similar for distributed rate limiting
    # This is a simplified version
    
    from datetime import datetime, timedelta
    
    # Store request timestamps (in production, use Redis)
    if 'request_timestamps' not in session:
        session['request_timestamps'] = {}
    
    key = f"{ip_address}:{endpoint}"
    
    if key not in session['request_timestamps']:
        session['request_timestamps'][key] = []
    
    # Clean old timestamps
    cutoff = datetime.utcnow() - timedelta(seconds=window)
    session['request_timestamps'][key] = [
        ts for ts in session['request_timestamps'][key] 
        if datetime.fromisoformat(ts) > cutoff
    ]
    
    # Check rate limit
    if len(session['request_timestamps'][key]) >= limit:
        logger.warning(f"Rate limit exceeded for {key}")
        return False
    
    # Add current timestamp
    session['request_timestamps'][key].append(datetime.utcnow().isoformat())
    session.modified = True
    
    return True