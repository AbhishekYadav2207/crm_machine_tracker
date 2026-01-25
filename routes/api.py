from flask import Blueprint, jsonify
from flask_login import login_required, current_user
from models import CHC, Machine, Booking, MachineUsage, db
from sqlalchemy import func
from datetime import datetime, timedelta
from decorators import login_required_custom, govt_admin_required, chc_admin_required

api_bp = Blueprint('api', __name__, url_prefix='/api')

@api_bp.route('/stats/summary')
@login_required_custom
@govt_admin_required
def stats_summary():
    """Returns high-level KPIs for the dashboard header."""
    try:
        total_chcs = CHC.query.count()
        total_machines = Machine.query.count()
        total_bookings = Booking.query.count()
        total_hours = db.session.query(func.sum(Machine.total_hours_used)).scalar() or 0
        
        active = Machine.query.filter_by(status='In Use').count()
        maintenance = Machine.query.filter_by(status='Maintenance').count()

        return jsonify({
            "total_chcs": total_chcs,
            "total_machines": total_machines,
            "total_bookings": total_bookings,
            "total_hours": round(float(total_hours), 1),
            "active_machines": active,
            "maintenance_machines": maintenance
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@api_bp.route('/state/<state_name>/districts')
@login_required_custom
@govt_admin_required
def get_districts_by_state(state_name):
    """Returns list of districts and their aggregated stats for a given state."""
    results = db.session.query(
        CHC.district,
        func.count(Machine.machine_id).label('machine_count'),
        func.sum(Machine.total_hours_used).label('total_hours')
    ).join(Machine).filter(CHC.state == state_name).group_by(CHC.district).all()
    
    data = []
    for r in results:
        data.append({
            "name": r.district,
            "machines": r.machine_count,
            "hours": round(float(r.total_hours or 0), 1)
        })
    
    return jsonify(data)

@api_bp.route('/chc/<int:chc_id>/machines')
@login_required_custom
def get_chc_machines(chc_id):
    """Returns all machines for a specific CHC."""
    # Check if user has access
    if current_user.role == 'CHC_ADMIN' and current_user.chc_id != chc_id:
        return jsonify({"error": "Unauthorized access"}), 403
    
    machines = Machine.query.filter_by(chc_id=chc_id).all()
    data = []
    for m in machines:
        data.append({
            "id": m.machine_id,
            "name": m.machine_name,
            "code": m.machine_code,
            "status": m.status,
            "total_hours": float(m.total_hours_used)
        })
    return jsonify(data)

@api_bp.route('/machine/<int:machine_id>/details')
@login_required_custom
def get_machine_details(machine_id):
    """Returns detailed history and stats for a specific machine."""
    m = Machine.query.get_or_404(machine_id)
    
    # Check access permissions
    if current_user.role == 'CHC_ADMIN' and m.chc_id != current_user.chc_id:
        return jsonify({"error": "Unauthorized access"}), 403
    
    # Recent Usages
    recent_usages = MachineUsage.query.filter_by(machine_id=machine_id)\
        .order_by(MachineUsage.usage_date.desc()).limit(10).all()
    
    history_data = []
    for u in recent_usages:
        history_data.append({
            "date": u.usage_date.strftime('%Y-%m-%d'),
            "hours": float(u.total_usage_hours),
            "farmer": u.farmer_name,
            "purpose": u.purpose
        })
        
    return jsonify({
        "id": m.machine_id,
        "name": m.machine_name,
        "type": m.machine_type,
        "status": m.status,
        "total_hours": float(m.total_hours_used),
        "history": history_data
    })