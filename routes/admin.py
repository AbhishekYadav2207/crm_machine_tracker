from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from models import CHC, Machine, Booking, MachineUsage, db
from sqlalchemy import func, extract
import json
from datetime import datetime, timedelta

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

def check_govt_admin():
    if not current_user.is_authenticated or current_user.role != 'GOVT_ADMIN':
        return False
    return True

@admin_bp.before_request
def restrict_access():
    if not check_govt_admin():
        flash('Unauthorized access', 'danger')
        return redirect(url_for('auth.login'))

@admin_bp.route('/dashboard')
def dashboard():
    # Pass initial state list for the static interactive grid
    # KPIs are loaded via AJAX now
    states = db.session.query(CHC.state).distinct().filter(CHC.state != None).all()
    states_list = [s[0] for s in states]
    
    return render_template('admin/dashboard_v2.html', states=states_list)

@admin_bp.route('/analytics/regional')
def regional_analytics():
    # State-wise performance
    state_stats = db.session.query(
        CHC.state,
        func.count(CHC.chc_id).label('chc_count'),
        func.sum(Machine.total_hours_used).label('total_hours')
    ).join(Machine).group_by(CHC.state).all()

    # Prepare data for State Chart
    state_labels = [s[0] for s in state_stats]
    state_hours = [float(s[2] or 0) for s in state_stats]

    # District Performance Table (Top 20)
    district_stats = db.session.query(
        CHC.district,
        CHC.state,
        func.count(Machine.machine_id).label('machine_count'),
        func.sum(Machine.total_hours_used).label('district_hours')
    ).join(Machine).group_by(CHC.district, CHC.state).order_by(func.sum(Machine.total_hours_used).desc()).limit(20).all()

    return render_template('admin/regional_analytics.html',
                           state_stats=state_stats,
                           district_stats=district_stats,
                           state_labels=json.dumps(state_labels),
                           state_hours=json.dumps(state_hours))

@admin_bp.route('/analytics/machines')
def machine_analytics():
    # Machine Type Distribution
    type_dist = db.session.query(
        Machine.machine_type,
        func.count(Machine.machine_id)
    ).group_by(Machine.machine_type).all()
    
    type_labels = [t[0] for t in type_dist]
    type_counts = [t[1] for t in type_dist]

    # Status Distribution
    status_dist = db.session.query(
        Machine.status,
        func.count(Machine.machine_id)
    ).group_by(Machine.status).all()
    
    status_labels = [s[0] for s in status_dist]
    status_counts = [s[1] for s in status_dist]

    # Top Utilized Machines
    top_machines = Machine.query.order_by(Machine.total_hours_used.desc()).limit(10).all()

    # Maintenance List
    maintenance_machines = Machine.query.filter_by(status='Maintenance').all()

    return render_template('admin/machine_analytics.html',
                           type_labels=json.dumps(type_labels),
                           type_counts=json.dumps(type_counts),
                           status_labels=json.dumps(status_labels),
                           status_counts=json.dumps(status_counts),
                           top_machines=top_machines,
                           maintenance_machines=maintenance_machines)
