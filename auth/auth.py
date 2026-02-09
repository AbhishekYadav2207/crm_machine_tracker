from flask_login import LoginManager, current_user
from flask import redirect, url_for, flash
from models.models import User

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to access this page.'
login_manager.login_message_category = 'warning'

@login_manager.user_loader
def load_user(user_id):
    """Load user by ID for Flask-Login"""
    try:
        return User.query.get(int(user_id))
    except:
        return None

@login_manager.unauthorized_handler
def unauthorized():
    """Handle unauthorized access attempts"""
    flash('You need to be logged in to access this page.', 'danger')
    return redirect(url_for('login'))