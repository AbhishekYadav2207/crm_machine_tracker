from flask_login import LoginManager, current_user
from flask import redirect, url_for, flash
from models import User

login_manager = LoginManager()
login_manager.login_view = 'login'  # Changed from 'auth.login'
login_manager.login_message = 'Please log in to access this page.'
login_manager.login_message_category = 'warning'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@login_manager.unauthorized_handler
def unauthorized():
    flash('You need to be logged in to access this page.', 'danger')
    return redirect(url_for('login'))