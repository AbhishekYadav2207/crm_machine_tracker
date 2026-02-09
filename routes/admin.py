from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from models.models import CHC, Machine, Booking, MachineUsage, db, User
from auth.decorators import login_required_custom, govt_admin_required
from sqlalchemy import func, extract, and_, or_
import json
from datetime import datetime, timedelta
from utils.email_utils import send_email

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.route('/dashboard')
@login_required_custom
@govt_admin_required
def dashboard():
    """Government admin dashboard with KPIs"""
    # Calculate KPIs for the dashboard
    total_chcs = CHC.query.count()
    total_machines = Machine.query.count()
    
    active_machines = Machine.query.filter_by(status='In Use').count()
    idle_machines = Machine.query.filter_by(status='Idle').count()
    maintenance_machines = Machine.query.filter_by(status='Maintenance').count()
    
    total_hours = db.session.query(func.sum(Machine.total_hours_used)).scalar() or 0
    
    # Recent Bookings (Last 5)
    recent_bookings = Booking.query.order_by(Booking.created_at.desc()).limit(5).all()
    
    # Recent CHC Activity
    chcs = CHC.query.order_by(CHC.chc_id.desc()).limit(5).all()
    
    # Monthly utilization trend (last 6 months)
    six_months_ago = datetime.utcnow() - timedelta(days=180)
    
    monthly_usage = db.session.query(
        extract('year', MachineUsage.usage_date).label('year'),
        extract('month', MachineUsage.usage_date).label('month'),
        func.sum(MachineUsage.total_usage_hours).label('total_hours')
    ).filter(
        MachineUsage.usage_date >= six_months_ago
    ).group_by(
        extract('year', MachineUsage.usage_date),
        extract('month', MachineUsage.usage_date)
    ).order_by(
        extract('year', MachineUsage.usage_date).desc(),
        extract('month', MachineUsage.usage_date).desc()
    ).limit(6).all()
    
    # Prepare monthly data for chart
    monthly_labels = []
    monthly_hours = []
    
    for usage in monthly_usage:
        monthly_labels.append(f"{int(usage.month)}/{int(usage.year)}")
        monthly_hours.append(float(usage.total_hours or 0))
    
    monthly_labels.reverse()
    monthly_hours.reverse()

    return render_template('admin/dashboard.html', 
                         total_chcs=total_chcs,
                         total_machines=total_machines,
                         active_machines=active_machines,
                         idle_machines=idle_machines,
                         maintenance_machines=maintenance_machines,
                         total_hours=round(float(total_hours), 1),
                         recent_bookings=recent_bookings,
                         chcs=chcs,
                         monthly_labels=json.dumps(monthly_labels),
                         monthly_hours=json.dumps(monthly_hours))

@admin_bp.route('/analytics')
@login_required_custom
@govt_admin_required
def analytics_overview():
    """Advanced analytics with filters"""
    selected_state = request.args.get('state', '')
    selected_district = request.args.get('district', '')
    
    # Base query for machine distribution
    query = db.session.query(
        Machine.machine_type,
        func.count(Machine.machine_id).label('count'),
        func.sum(Machine.total_hours_used).label('total_hours'),
        func.avg(Machine.total_hours_used).label('avg_hours')
    ).join(CHC)
    
    # Apply filters
    if selected_state:
        query = query.filter(CHC.state == selected_state)
        if selected_district:
            query = query.filter(CHC.district == selected_district)
    
    distribution = query.group_by(Machine.machine_type).all()
    
    # Get top CHCs by utilization
    chc_query = db.session.query(
        CHC.chc_id,
        CHC.chc_name,
        CHC.district,
        CHC.state,
        func.count(Machine.machine_id).label('machine_count'),
        func.sum(Machine.total_hours_used).label('total_hours'),
        func.avg(Machine.total_hours_used).label('avg_hours_per_machine')
    ).join(Machine)
    
    if selected_state:
        chc_query = chc_query.filter(CHC.state == selected_state)
        if selected_district:
            chc_query = chc_query.filter(CHC.district == selected_district)
    
    top_chcs = chc_query.group_by(CHC.chc_id, CHC.chc_name, CHC.district, CHC.state)\
        .order_by(func.sum(Machine.total_hours_used).desc()).limit(10).all()
    
    # Get available states and districts for dropdowns
    states = db.session.query(CHC.state).distinct().filter(CHC.state != None).order_by(CHC.state).all()
    states_list = [s[0] for s in states]
    
    districts_list = []
    if selected_state:
        districts = db.session.query(CHC.district).distinct()\
            .filter(CHC.state == selected_state, CHC.district != None)\
            .order_by(CHC.district).all()
        districts_list = [d[0] for d in districts]
    
    # Aggregate stats
    total_machines = sum(d[1] for d in distribution)
    total_utilization = sum(float(d[2] or 0) for d in distribution)
    avg_utilization = total_utilization / total_machines if total_machines > 0 else 0
    
    # Status distribution
    status_query = db.session.query(
        Machine.status,
        func.count(Machine.machine_id).label('count')
    )
    
    if selected_state:
        status_query = status_query.join(CHC).filter(CHC.state == selected_state)
        if selected_district:
            status_query = status_query.filter(CHC.district == selected_district)
    
    status_distribution = status_query.group_by(Machine.status).all()
    
    return render_template('admin/analytics.html',
                         distribution=distribution,
                         top_chcs=top_chcs,
                         states=states_list,
                         districts=districts_list,
                         selected_state=selected_state,
                         selected_district=selected_district,
                         total_machines=total_machines,
                         total_utilization=round(total_utilization, 1),
                         avg_utilization=round(avg_utilization, 1),
                         status_distribution=status_distribution)

@admin_bp.route('/analytics/regional')
@login_required_custom
@govt_admin_required
def regional_analytics():
    """State-wise and district-wise performance analytics"""
    # State-wise performance
    state_stats = db.session.query(
        CHC.state,
        func.count(CHC.chc_id).label('chc_count'),
        func.count(Machine.machine_id).label('machine_count'),
        func.sum(Machine.total_hours_used).label('total_hours'),
        func.avg(Machine.total_hours_used).label('avg_hours_per_machine')
    ).join(Machine).group_by(CHC.state).order_by(func.sum(Machine.total_hours_used).desc()).all()

    # Prepare data for State Chart
    state_labels = [s[0] for s in state_stats]
    state_hours = [float(s[3] or 0) for s in state_stats]
    state_machines = [s[2] for s in state_stats]

    # District Performance Table (Top 20)
    district_stats = db.session.query(
        CHC.district,
        CHC.state,
        func.count(CHC.chc_id).label('chc_count'),
        func.count(Machine.machine_id).label('machine_count'),
        func.sum(Machine.total_hours_used).label('district_hours'),
        func.avg(Machine.total_hours_used).label('avg_hours_per_machine')
    ).join(Machine).group_by(CHC.district, CHC.state)\
     .order_by(func.sum(Machine.total_hours_used).desc()).limit(20).all()

    # Top performing machines
    top_machines = db.session.query(
        Machine.machine_name,
        Machine.machine_code,
        CHC.chc_name,
        CHC.district,
        CHC.state,
        Machine.total_hours_used
    ).join(CHC).order_by(Machine.total_hours_used.desc()).limit(10).all()

    return render_template('admin/regional_analytics.html',
                           state_stats=state_stats,
                           district_stats=district_stats,
                           top_machines=top_machines,
                           state_labels=json.dumps(state_labels),
                           state_hours=json.dumps(state_hours),
                           state_machines=json.dumps(state_machines))

@admin_bp.route('/analytics/machines')
@login_required_custom
@govt_admin_required
def machine_analytics():
    """Machine type and status analytics"""
    # Machine Type Distribution
    type_dist = db.session.query(
        Machine.machine_type,
        func.count(Machine.machine_id).label('count'),
        func.sum(Machine.total_hours_used).label('total_hours'),
        func.avg(Machine.total_hours_used).label('avg_hours')
    ).group_by(Machine.machine_type).all()
    
    type_labels = [t[0] for t in type_dist]
    type_counts = [t[1] for t in type_dist]
    type_hours = [float(t[2] or 0) for t in type_dist]

    # Status Distribution
    status_dist = db.session.query(
        Machine.status,
        func.count(Machine.machine_id).label('count'),
        func.sum(Machine.total_hours_used).label('total_hours')
    ).group_by(Machine.status).all()
    
    status_labels = [s[0] for s in status_dist]
    status_counts = [s[1] for s in status_dist]

    # Top Utilized Machines
    top_machines = Machine.query.order_by(Machine.total_hours_used.desc()).limit(15).all()

    # Maintenance List
    maintenance_machines = Machine.query.filter_by(status='Maintenance').all()

    # Underutilized machines (less than 10 hours total usage)
    underutilized_machines = Machine.query.filter(Machine.total_hours_used < 10).limit(10).all()

    return render_template('admin/machine_analytics.html',
                           type_dist=type_dist,
                           type_labels=json.dumps(type_labels),
                           type_counts=json.dumps(type_counts),
                           type_hours=json.dumps(type_hours),
                           status_labels=json.dumps(status_labels),
                           status_counts=json.dumps(status_counts),
                           top_machines=top_machines,
                           maintenance_machines=maintenance_machines,
                           underutilized_machines=underutilized_machines)

@admin_bp.route('/chcs')
@login_required_custom
@govt_admin_required
def chc_management():
    """Manage all CHCs"""
    query = request.args.get('q', '')
    if query:
        search = f"%{query}%"
        chcs = CHC.query.filter(
            or_(
                CHC.chc_name.ilike(search),
                CHC.location.ilike(search),
                CHC.district.ilike(search),
                CHC.state.ilike(search),
                CHC.pincode.ilike(search)
            )
        ).order_by(CHC.chc_name).all()
    else:
        chcs = CHC.query.order_by(CHC.state, CHC.district, CHC.chc_name).all()
    
    return render_template('admin/chc_management.html', chcs=chcs, query=query)

@admin_bp.route('/chc/<int:chc_id>')
@login_required_custom
@govt_admin_required
def chc_details(chc_id):
    """View detailed information about a specific CHC"""
    chc = CHC.query.get_or_404(chc_id)
    machines = Machine.query.filter_by(chc_id=chc_id).all()
    bookings = Booking.query.filter_by(chc_id=chc_id).order_by(Booking.created_at.desc()).limit(10).all()
    users = db.session.query(User).filter_by(chc_id=chc_id).all()
    
    # Statistics
    total_machines = len(machines)
    active_machines = len([m for m in machines if m.status == 'In Use'])
    total_hours = sum(float(m.total_hours_used) for m in machines)
    
    return render_template('admin/chc_details.html', 
                         chc=chc, 
                         machines=machines, 
                         bookings=bookings,
                         users=users,
                         total_machines=total_machines,
                         active_machines=active_machines,
                         total_hours=round(total_hours, 1))