from flask import Blueprint, jsonify, request
from models.models import CHC, Machine, Booking, MachineUsage, db, User
from auth.decorators import login_required_custom, govt_admin_required, chc_admin_required
from flask_login import current_user
from sqlalchemy import func, extract
from datetime import datetime, timedelta
import json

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
        
        active_machines = Machine.query.filter_by(status='In Use').count()
        idle_machines = Machine.query.filter_by(status='Idle').count()
        maintenance_machines = Machine.query.filter_by(status='Maintenance').count()
        
        # Recent bookings (last 7 days)
        week_ago = datetime.utcnow() - timedelta(days=7)
        recent_bookings = Booking.query.filter(Booking.created_at >= week_ago).count()

        return jsonify({
            "success": True,
            "data": {
                "total_chcs": total_chcs,
                "total_machines": total_machines,
                "total_bookings": total_bookings,
                "total_hours": round(float(total_hours), 1),
                "active_machines": active_machines,
                "idle_machines": idle_machines,
                "maintenance_machines": maintenance_machines,
                "recent_bookings": recent_bookings
            }
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@api_bp.route('/state/<state_name>/districts')
@login_required_custom
@govt_admin_required
def get_districts_by_state(state_name):
    """Returns list of districts and their aggregated stats for a given state."""
    try:
        results = db.session.query(
            CHC.district,
            func.count(Machine.machine_id).label('machine_count'),
            func.sum(Machine.total_hours_used).label('total_hours'),
            func.avg(Machine.total_hours_used).label('avg_hours')
        ).join(Machine).filter(CHC.state == state_name).group_by(CHC.district).all()
        
        data = []
        for r in results:
            data.append({
                "name": r.district,
                "machines": r.machine_count,
                "hours": round(float(r.total_hours or 0), 1),
                "avg_hours": round(float(r.avg_hours or 0), 1)
            })
        
        return jsonify({
            "success": True,
            "state": state_name,
            "data": data
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@api_bp.route('/chc/<int:chc_id>/machines')
@login_required_custom
def get_chc_machines(chc_id):
    """Returns all machines for a specific CHC."""
    try:
        # Check if user has access
        if current_user.role == 'CHC_ADMIN' and current_user.chc_id != chc_id:
            return jsonify({"success": False, "error": "Unauthorized access"}), 403
        
        machines = Machine.query.filter_by(chc_id=chc_id).order_by(Machine.machine_name).all()
        data = []
        for m in machines:
            data.append({
                "id": m.machine_id,
                "name": m.machine_name,
                "code": m.machine_code,
                "type": m.machine_type,
                "status": m.status,
                "total_hours": round(float(m.total_hours_used), 1),
                "last_used": m.last_used_date.strftime('%Y-%m-%d') if m.last_used_date else None,
                "purchase_year": m.purchase_year
            })
        return jsonify({
            "success": True,
            "chc_id": chc_id,
            "data": data
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@api_bp.route('/machine/<int:machine_id>/details')
@login_required_custom
def get_machine_details(machine_id):
    """Returns detailed history and stats for a specific machine."""
    try:
        m = Machine.query.get_or_404(machine_id)
        
        # Check access permissions
        if current_user.role == 'CHC_ADMIN' and m.chc_id != current_user.chc_id:
            return jsonify({"success": False, "error": "Unauthorized access"}), 403
        
        # Recent Usages
        recent_usages = MachineUsage.query.filter_by(machine_id=machine_id)\
            .order_by(MachineUsage.usage_date.desc()).limit(10).all()
        
        history_data = []
        for u in recent_usages:
            history_data.append({
                "date": u.usage_date.strftime('%Y-%m-%d'),
                "hours": round(float(u.total_usage_hours), 1),
                "farmer": u.farmer_name,
                "purpose": u.purpose,
                "crop_type": u.crop_type,
                "area": round(float(u.field_area_covered), 2) if u.field_area_covered else None
            })
        
        # Booking history
        bookings = Booking.query.filter_by(machine_id=machine_id)\
            .order_by(Booking.start_date.desc()).limit(5).all()
        
        booking_data = []
        for b in bookings:
            booking_data.append({
                "id": b.booking_id,
                "start_date": b.start_date.strftime('%Y-%m-%d'),
                "end_date": b.end_date.strftime('%Y-%m-%d'),
                "status": b.booking_status,
                "farmer": b.farmer_name
            })
            
        return jsonify({
            "success": True,
            "data": {
                "id": m.machine_id,
                "name": m.machine_name,
                "code": m.machine_code,
                "type": m.machine_type,
                "status": m.status,
                "total_hours": round(float(m.total_hours_used), 1),
                "avg_monthly_hours": round(float(m.avg_monthly_usage), 1),
                "purchase_year": m.purchase_year,
                "last_used": m.last_used_date.strftime('%Y-%m-%d') if m.last_used_date else None,
                "last_serviced": m.last_serviced_date.strftime('%Y-%m-%d') if m.last_serviced_date else None,
                "history": history_data,
                "bookings": booking_data
            }
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@api_bp.route('/usage/trend')
@login_required_custom
@govt_admin_required
def get_usage_trend():
    """Returns usage trend data for charts."""
    try:
        # Get parameters
        period = request.args.get('period', 'monthly')  # monthly, weekly, yearly
        limit = int(request.args.get('limit', 12))
        
        if period == 'monthly':
            # Monthly usage for last N months
            result = db.session.query(
                extract('year', MachineUsage.usage_date).label('year'),
                extract('month', MachineUsage.usage_date).label('month'),
                func.sum(MachineUsage.total_usage_hours).label('total_hours'),
                func.count(MachineUsage.usage_id).label('usage_count')
            ).group_by(
                extract('year', MachineUsage.usage_date),
                extract('month', MachineUsage.usage_date)
            ).order_by(
                extract('year', MachineUsage.usage_date).desc(),
                extract('month', MachineUsage.usage_date).desc()
            ).limit(limit).all()
            
            data = []
            for r in result:
                data.append({
                    "period": f"{int(r.month)}/{int(r.year)}",
                    "hours": round(float(r.total_hours or 0), 1),
                    "count": r.usage_count
                })
            data.reverse()  # Sort chronologically
            
        elif period == 'weekly':
            # Weekly usage for last N weeks
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(weeks=limit)
            
            # This is a simplified version - in production, use proper week grouping
            result = db.session.query(
                extract('year', MachineUsage.usage_date).label('year'),
                extract('week', MachineUsage.usage_date).label('week'),
                func.sum(MachineUsage.total_usage_hours).label('total_hours')
            ).filter(
                MachineUsage.usage_date >= start_date
            ).group_by(
                extract('year', MachineUsage.usage_date),
                extract('week', MachineUsage.usage_date)
            ).order_by(
                extract('year', MachineUsage.usage_date).desc(),
                extract('week', MachineUsage.usage_date).desc()
            ).limit(limit).all()
            
            data = []
            for r in result:
                data.append({
                    "period": f"Week {int(r.week)}, {int(r.year)}",
                    "hours": round(float(r.total_hours or 0), 1)
                })
            data.reverse()
            
        else:  # yearly
            # Yearly usage
            result = db.session.query(
                extract('year', MachineUsage.usage_date).label('year'),
                func.sum(MachineUsage.total_usage_hours).label('total_hours'),
                func.count(MachineUsage.usage_id).label('usage_count')
            ).group_by(
                extract('year', MachineUsage.usage_date)
            ).order_by(
                extract('year', MachineUsage.usage_date).desc()
            ).limit(limit).all()
            
            data = []
            for r in result:
                data.append({
                    "period": str(int(r.year)),
                    "hours": round(float(r.total_hours or 0), 1),
                    "count": r.usage_count
                })
            data.reverse()
        
        return jsonify({
            "success": True,
            "period": period,
            "data": data
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@api_bp.route('/crop/distribution')
@login_required_custom
def get_crop_distribution():
    """Returns crop type distribution data."""
    try:
        # Check if user is CHC admin or govt admin
        if current_user.role == 'CHC_ADMIN':
            # Only show data for user's CHC
            result = db.session.query(
                MachineUsage.crop_type,
                func.sum(MachineUsage.total_usage_hours).label('total_hours'),
                func.sum(MachineUsage.field_area_covered).label('total_area'),
                func.count(MachineUsage.usage_id).label('usage_count')
            ).filter(
                MachineUsage.chc_id == current_user.chc_id,
                MachineUsage.crop_type != None
            ).group_by(MachineUsage.crop_type).all()
        else:
            # Govt admin sees all data
            result = db.session.query(
                MachineUsage.crop_type,
                func.sum(MachineUsage.total_usage_hours).label('total_hours'),
                func.sum(MachineUsage.field_area_covered).label('total_area'),
                func.count(MachineUsage.usage_id).label('usage_count')
            ).filter(
                MachineUsage.crop_type != None
            ).group_by(MachineUsage.crop_type).all()
        
        data = []
        total_hours = 0
        for r in result:
            hours = round(float(r.total_hours or 0), 1)
            area = round(float(r.total_area or 0), 2)
            total_hours += hours
            
            data.append({
                "crop_type": r.crop_type,
                "hours": hours,
                "area": area,
                "count": r.usage_count,
                "percentage": 0  # Will calculate below
            })
        
        # Calculate percentages
        if total_hours > 0:
            for item in data:
                item["percentage"] = round((item["hours"] / total_hours) * 100, 1)
        
        return jsonify({
            "success": True,
            "data": data,
            "total_hours": round(total_hours, 1)
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@api_bp.route('/chc/<int:chc_id>/stats')
@login_required_custom
def get_chc_stats(chc_id):
    """Returns statistics for a specific CHC."""
    try:
        # Check access
        if current_user.role == 'CHC_ADMIN' and current_user.chc_id != chc_id:
            return jsonify({"success": False, "error": "Unauthorized access"}), 403
        
        # Get CHC
        chc = CHC.query.get_or_404(chc_id)
        
        # Get machines
        machines = Machine.query.filter_by(chc_id=chc_id).all()
        
        # Calculate statistics
        total_machines = len(machines)
        active_machines = len([m for m in machines if m.status == 'In Use'])
        idle_machines = len([m for m in machines if m.status == 'Idle'])
        maintenance_machines = len([m for m in machines if m.status == 'Maintenance'])
        
        total_hours = sum(float(m.total_hours_used) for m in machines)
        avg_hours_per_machine = total_hours / total_machines if total_machines > 0 else 0
        
        # Recent bookings
        recent_bookings = Booking.query.filter_by(chc_id=chc_id)\
            .order_by(Booking.created_at.desc()).limit(5).all()
        
        booking_data = []
        for b in recent_bookings:
            booking_data.append({
                "id": b.booking_id,
                "machine": b.machine.machine_name,
                "farmer": b.farmer_name,
                "status": b.booking_status,
                "dates": f"{b.start_date} to {b.end_date}"
            })
        
        # Monthly usage
        current_month = datetime.utcnow().month
        current_year = datetime.utcnow().year
        
        monthly_usage = db.session.query(
            func.sum(MachineUsage.total_usage_hours)
        ).filter(
            MachineUsage.chc_id == chc_id,
            extract('month', MachineUsage.usage_date) == current_month,
            extract('year', MachineUsage.usage_date) == current_year
        ).scalar() or 0
        
        return jsonify({
            "success": True,
            "data": {
                "chc_info": {
                    "id": chc.chc_id,
                    "name": chc.chc_name,
                    "location": chc.location,
                    "district": chc.district,
                    "state": chc.state
                },
                "statistics": {
                    "total_machines": total_machines,
                    "active_machines": active_machines,
                    "idle_machines": idle_machines,
                    "maintenance_machines": maintenance_machines,
                    "total_hours": round(float(total_hours), 1),
                    "avg_hours_per_machine": round(float(avg_hours_per_machine), 1),
                    "monthly_usage": round(float(monthly_usage), 1)
                },
                "recent_bookings": booking_data
            }
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500