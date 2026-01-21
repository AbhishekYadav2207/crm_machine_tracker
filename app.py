from flask import Flask, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import check_password_hash
from config import Config
from models import db, User
from auth import login_manager
from routes.public import public_bp
from routes.chc import chc_bp
from routes.admin import admin_bp
from routes.api import api_bp

app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions
db.init_app(app)
login_manager.init_app(app)

# Register Blueprints
app.register_blueprint(public_bp)
app.register_blueprint(chc_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(api_bp)

# Login Route (Global for simplicity, or could be in auth blueprint)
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
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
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
    logout_user()
    return redirect(url_for('public.index'))

def init_db():
    with app.app_context():
        db.create_all()

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
