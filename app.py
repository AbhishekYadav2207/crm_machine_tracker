from flask import Flask, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import check_password_hash
from config import Config
from models import db, User
from auth import login_manager
import os
from datetime import timedelta, datetime
import json
from security import add_security_headers, check_session_timeout

# After app creation
app = Flask(__name__)
app.config.from_object(Config)

# Enhanced session security
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY') or 'your-very-secure-secret-key-change-in-production'
app.config['SESSION_COOKIE_SECURE'] = True  # Use HTTPS in production
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=1)
app.config['REMEMBER_COOKIE_SECURE'] = True
app.config['REMEMBER_COOKIE_HTTPONLY'] = True
app.config['REMEMBER_COOKIE_DURATION'] = timedelta(days=7)

# Register security middleware
@app.before_request
def before_request():
    """Check session timeout before each request"""
    if not check_session_timeout():
        from flask_login import logout_user
        logout_user()
        return redirect(url_for('login'))

@app.after_request
def after_request(response):
    """Add security headers after each request"""
    return add_security_headers(response)

# Initialize extensions
db.init_app(app)
login_manager.init_app(app)

# Register Blueprints
from routes.public import public_bp
from routes.chc import chc_bp
from routes.admin import admin_bp
from routes.api import api_bp

app.register_blueprint(public_bp)
app.register_blueprint(chc_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(api_bp)

# Login Route
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        if current_user.role == 'CHC_ADMIN':
            return redirect(url_for('chc.dashboard'))
        elif current_user.role == 'GOVT_ADMIN':
            return redirect(url_for('admin.dashboard'))
            
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = request.form.get('remember')  # Add remember me option
        
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user, remember=remember)
            
            # Update last login
            user.last_login = datetime.utcnow()
            db.session.commit()
            
            flash(f'Welcome back, {user.full_name}!', 'success')
            
            if user.role == 'CHC_ADMIN':
                return redirect(url_for('chc.dashboard'))
            elif user.role == 'GOVT_ADMIN':
                return redirect(url_for('admin.dashboard'))
        else:
            flash('Invalid username or password', 'danger')
            
    return render_template('auth/login.html')

@app.route('/logout')
@login_required
def logout():
    # Clear user data from session
    logout_user()
    # Add security headers to prevent caching
    response = redirect(url_for('public.index'))
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    flash('You have been logged out successfully.', 'success')
    return response

def init_db():
    with app.app_context():
        db.create_all()

if __name__ == '__main__':
    init_db()
    app.run(debug=True)