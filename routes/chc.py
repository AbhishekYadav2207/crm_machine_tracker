from flask import Blueprint, render_template, request, redirect, url_for, flash
from models.models import db, Machine, Booking, MachineUsage, CHC, User
from auth.decorators import chc_admin_required, login_required_custom
from flask_login import current_user
from datetime import datetime, time
from utils.email_utils import send_email
import math
from sqlalchemy import extract

chc_bp = Blueprint('chc', __name__, url_prefix='/chc')

@chc_bp.route('/dashboard')
@login_required_custom
@chc_admin_required
def dashboard():
    """CHC Admin Dashboard"""
    # Get CHC details
    chc = CHC.query.get(current_user.chc_id)
    
    # Get machines for this CHC
    machines = Machine.query.filter_by(chc_id=current_user.chc_id).all()
    
    # Statistics
    total_machines = len(machines)
    active_machines = len([m for m in machines if m.status == 'In Use'])
    idle_machines = len([m for m in machines if m.status == 'Idle'])
    maintenance_machines = len([m for m in machines if m.status == 'Maintenance'])
    
    total_hours = sum(float(m.total_hours_used) for m in machines)
    avg_utilization = total_hours / total_machines if total_machines > 0 else 0
    
    # Recent Bookings (Last 5)
    recent_bookings = Booking.query.filter_by(chc_id=current_user.chc_id)\
        .order_by(Booking.created_at.desc()).limit(5).all()
    
    # Pending Approvals
    pending_bookings = Booking.query.filter_by(
        chc_id=current_user.chc_id, 
        booking_status='Pending'
    ).count()
    
    # Active Bookings
    active_bookings = Booking.query.filter_by(
        chc_id=current_user.chc_id,
        booking_status='Active'
    ).count()
    
    # Recent Usage
    recent_usage = MachineUsage.query.filter_by(chc_id=current_user.chc_id)\
        .order_by(MachineUsage.usage_date.desc()).limit(5).all()

    return render_template('chc/dashboard.html', 
                         chc=chc,
                         machines=machines,
                         total_machines=total_machines,
                         active_machines=active_machines,
                         idle_machines=idle_machines,
                         maintenance_machines=maintenance_machines,
                         total_hours=round(total_hours, 1),
                         avg_utilization=round(avg_utilization, 1),
                         recent_bookings=recent_bookings,
                         pending_bookings=pending_bookings,
                         active_bookings=active_bookings,
                         recent_usage=recent_usage)

@chc_bp.route('/machines')
@login_required_custom
@chc_admin_required
def machine_list():
    """List all machines in the CHC"""
    machines = Machine.query.filter_by(chc_id=current_user.chc_id).order_by(Machine.machine_name).all()
    chc = CHC.query.get(current_user.chc_id)
    return render_template('chc/machine_list.html', machines=machines, chc=chc)

@chc_bp.route('/machines/add', methods=['GET', 'POST'])
@login_required_custom
@chc_admin_required
def add_machine():
    """Add a new machine to the CHC"""
    if request.method == 'POST':
        machine_code = request.form.get('machine_code', '').strip()
        machine_name = request.form.get('machine_name', '').strip()
        machine_type = request.form.get('machine_type', '').strip()
        purchase_year = request.form.get('purchase_year', '').strip()
        
        # Validation
        if not all([machine_code, machine_name, machine_type, purchase_year]):
            flash('All fields are required', 'danger')
            return render_template('chc/manage_machines.html', action='Add')
        
        try:
            purchase_year = int(purchase_year)
            if purchase_year < 2000 or purchase_year > datetime.now().year:
                flash('Invalid purchase year', 'danger')
                return render_template('chc/manage_machines.html', action='Add')
        except ValueError:
            flash('Invalid purchase year format', 'danger')
            return render_template('chc/manage_machines.html', action='Add')
        
        # Check for duplicate machine code
        existing = Machine.query.filter_by(machine_code=machine_code).first()
        if existing:
            flash(f'Machine code {machine_code} already exists', 'danger')
            return render_template('chc/manage_machines.html', action='Add')
        
        # Create new machine
        new_machine = Machine(
            machine_code=machine_code,
            machine_name=machine_name,
            machine_type=machine_type,
            purchase_year=purchase_year,
            chc_id=current_user.chc_id,
            status='Idle'
        )
        
        # Update CHC total machines count
        chc = CHC.query.get(current_user.chc_id)
        chc.total_machines += 1
        
        try:
            db.session.add(new_machine)
            db.session.commit()
            flash('Machine added successfully', 'success')
            return redirect(url_for('chc.machine_list'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error adding machine: {str(e)}', 'danger')
            return render_template('chc/manage_machines.html', action='Add')
            
    return render_template('chc/manage_machines.html', action='Add')

@chc_bp.route('/machines/edit/<int:machine_id>', methods=['GET', 'POST'])
@login_required_custom
@chc_admin_required
def edit_machine(machine_id):
    """Edit an existing machine"""
    machine = Machine.query.get_or_404(machine_id)
    
    # Check if machine belongs to current user's CHC
    if machine.chc_id != current_user.chc_id:
        flash('Unauthorized access to this machine', 'danger')
        return redirect(url_for('chc.dashboard'))
        
    if request.method == 'POST':
        machine_name = request.form.get('machine_name', '').strip()
        machine_type = request.form.get('machine_type', '').strip()
        purchase_year = request.form.get('purchase_year', '').strip()
        
        # Validation
        if not all([machine_name, machine_type, purchase_year]):
            flash('All fields are required', 'danger')
            return render_template('chc/manage_machines.html', action='Edit', machine=machine)
        
        try:
            purchase_year = int(purchase_year)
            if purchase_year < 2000 or purchase_year > datetime.now().year:
                flash('Invalid purchase year', 'danger')
                return render_template('chc/manage_machines.html', action='Edit', machine=machine)
        except ValueError:
            flash('Invalid purchase year format', 'danger')
            return render_template('chc/manage_machines.html', action='Edit', machine=machine)
        
        # Update machine
        machine.machine_name = machine_name
        machine.machine_type = machine_type
        machine.purchase_year = purchase_year
        
        try:
            db.session.commit()
            flash('Machine updated successfully', 'success')
            return redirect(url_for('chc.machine_list'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating machine: {str(e)}', 'danger')
            return render_template('chc/manage_machines.html', action='Edit', machine=machine)
        
    return render_template('chc/manage_machines.html', action='Edit', machine=machine)

@chc_bp.route('/machines/delete/<int:machine_id>')
@login_required_custom
@chc_admin_required
def delete_machine(machine_id):
    """Delete a machine (with confirmation in template)"""
    machine = Machine.query.get_or_404(machine_id)
    
    # Check if machine belongs to current user's CHC
    if machine.chc_id != current_user.chc_id:
        flash('Unauthorized access to this machine', 'danger')
        return redirect(url_for('chc.machine_list'))
    
    # Check if machine has active bookings
    active_bookings = Booking.query.filter_by(
        machine_id=machine_id,
        booking_status='Active'
    ).count()
    
    if active_bookings > 0:
        flash('Cannot delete machine with active bookings', 'danger')
        return redirect(url_for('chc.machine_list'))
    
    # Update CHC total machines count
    chc = CHC.query.get(current_user.chc_id)
    chc.total_machines -= 1
    
    try:
        db.session.delete(machine)
        db.session.commit()
        flash('Machine deleted successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting machine: {str(e)}', 'danger')
    
    return redirect(url_for('chc.machine_list'))

@chc_bp.route('/machines/status/<int:machine_id>', methods=['POST'])
@login_required_custom
@chc_admin_required
def update_machine_status(machine_id):
    """Update machine status"""
    machine = Machine.query.get_or_404(machine_id)
    
    # Check if machine belongs to current user's CHC
    if machine.chc_id != current_user.chc_id:
        flash('Unauthorized', 'danger')
        return redirect(url_for('chc.dashboard'))
        
    new_status = request.form.get('status', '').strip()
    if new_status in ['Idle', 'In Use', 'Maintenance']:
        machine.status = new_status
        
        # Update last serviced date if status changed to Maintenance
        if new_status == 'Maintenance':
            machine.last_serviced_date = datetime.utcnow().date()
        
        try:
            db.session.commit()
            flash(f'Machine status updated to {new_status}', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Error updating status: {str(e)}', 'danger')
    
    return redirect(url_for('chc.machine_list'))

@chc_bp.route('/bookings')
@login_required_custom
@chc_admin_required
def manage_bookings():
    """Manage all bookings for the CHC"""
    status_filter = request.args.get('status', 'all')
    
    base_query = Booking.query.filter_by(chc_id=current_user.chc_id)
    
    if status_filter and status_filter != 'all':
        base_query = base_query.filter_by(booking_status=status_filter)
    
    bookings = base_query.order_by(Booking.created_at.desc()).all()
    
    # Statistics
    total_bookings = len(bookings)
    pending_bookings = Booking.query.filter_by(
        chc_id=current_user.chc_id,
        booking_status='Pending'
    ).count()
    
    active_bookings = Booking.query.filter_by(
        chc_id=current_user.chc_id,
        booking_status='Active'
    ).count()
    
    return render_template('chc/bookings.html', 
                         bookings=bookings, 
                         status_filter=status_filter,
                         total_bookings=total_bookings,
                         pending_bookings=pending_bookings,
                         active_bookings=active_bookings)

@chc_bp.route('/bookings/create', methods=['GET', 'POST'])
@login_required_custom
@chc_admin_required
def create_booking():
    """Create a new booking (for walk-in farmers)"""
    if request.method == 'POST':
        machine_id = request.form.get('machine_id')
        farmer_name = request.form.get('farmer_name', '').strip()
        farmer_contact = request.form.get('farmer_contact', '').strip()
        start_date_str = request.form.get('start_date')
        end_date_str = request.form.get('end_date')
        
        # Validation
        if not all([machine_id, farmer_name, farmer_contact, start_date_str, end_date_str]):
            flash('All fields are required', 'danger')
            return redirect(url_for('chc.create_booking'))
        
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            
            if start_date < datetime.utcnow().date():
                flash('Start date cannot be in the past.', 'danger')
                return redirect(url_for('chc.create_booking'))
            
            if end_date < start_date:
                flash('End date must be after start date.', 'danger')
                return redirect(url_for('chc.create_booking'))
                
        except ValueError:
            flash('Invalid date format', 'danger')
            return redirect(url_for('chc.create_booking'))
        
        # Check for overlapping bookings
        overlapping_booking = Booking.query.filter(
            Booking.machine_id == machine_id,
            Booking.booking_status.in_(['Approved', 'Active']),
            Booking.start_date <= end_date,
            Booking.end_date >= start_date
        ).first()
        
        if overlapping_booking:
            flash('This machine is already booked for the selected dates.', 'danger')
            return redirect(url_for('chc.create_booking'))
        
        # Create booking
        new_booking = Booking(
            chc_id=current_user.chc_id,
            machine_id=machine_id,
            booking_date=datetime.utcnow().date(),
            start_date=start_date,
            end_date=end_date,
            booking_status='Approved',
            farmer_name=farmer_name,
            farmer_contact=farmer_contact,
            approved_by=current_user.user_id
        )
        
        try:
            db.session.add(new_booking)
            db.session.commit()
            flash('Booking created successfully', 'success')
            return redirect(url_for('chc.manage_bookings'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating booking: {str(e)}', 'danger')
            return redirect(url_for('chc.create_booking'))
    
    # GET request - show form
    machines = Machine.query.filter_by(chc_id=current_user.chc_id, status='Idle').all()
    return render_template('chc/create_booking.html', machines=machines)

@chc_bp.route('/bookings/approve/<int:booking_id>')
@login_required_custom
@chc_admin_required
def approve_booking(booking_id):
    """Approve a pending booking"""
    booking = Booking.query.get_or_404(booking_id)
    
    # Check if booking belongs to current user's CHC
    if booking.chc_id != current_user.chc_id:
        flash('Unauthorized', 'danger')
        return redirect(url_for('chc.manage_bookings'))
    
    if booking.booking_status != 'Pending':
        flash('Only pending bookings can be approved', 'warning')
        return redirect(url_for('chc.manage_bookings'))
    
    # Check for overlapping approved bookings
    overlapping_booking = Booking.query.filter(
        Booking.machine_id == booking.machine_id,
        Booking.booking_status.in_(['Approved', 'Active']),
        Booking.start_date <= booking.end_date,
        Booking.end_date >= booking.start_date,
        Booking.booking_id != booking_id
    ).first()
    
    if overlapping_booking:
        flash('Cannot approve: Machine already booked for these dates', 'danger')
        return redirect(url_for('chc.manage_bookings'))
    
    # Approve booking
    booking.booking_status = 'Approved'
    booking.approved_by = current_user.user_id
    
    # Send approval email to farmer
    if booking.farmer_email:
        machine = Machine.query.get(booking.machine_id)
        chc = CHC.query.get(booking.chc_id)
        
        send_email(
            to_email=booking.farmer_email,
            subject=f"Booking Approved - {machine.machine_name}",
            body=f"""Dear {booking.farmer_name},

Your booking request has been APPROVED.

Booking Details:
- Machine: {machine.machine_name} ({machine.machine_code})
- CHC: {chc.chc_name}, {chc.location}
- Dates: {booking.start_date} to {booking.end_date}
- Booking ID: {booking.booking_id}
- Status: Approved

Please contact the CHC Admin for pickup/delivery coordination:
- Name: {current_user.full_name}
- Contact: {current_user.phone_no or chc.contact_number}

Thank you for using our service."""
        )
    
    try:
        db.session.commit()
        flash('Booking approved successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error approving booking: {str(e)}', 'danger')
    
    return redirect(url_for('chc.manage_bookings'))

@chc_bp.route('/bookings/reject/<int:booking_id>')
@login_required_custom
@chc_admin_required
def reject_booking(booking_id):
    """Reject a pending booking"""
    booking = Booking.query.get_or_404(booking_id)
    
    # Check if booking belongs to current user's CHC
    if booking.chc_id != current_user.chc_id:
        flash('Unauthorized', 'danger')
        return redirect(url_for('chc.manage_bookings'))
    
    if booking.booking_status != 'Pending':
        flash('Only pending bookings can be rejected', 'warning')
        return redirect(url_for('chc.manage_bookings'))
    
    # Reject booking
    booking.booking_status = 'Rejected'
    booking.approved_by = current_user.user_id
    
    # Send rejection email to farmer
    if booking.farmer_email:
        machine = Machine.query.get(booking.machine_id)
        
        send_email(
            to_email=booking.farmer_email,
            subject=f"Booking Rejected - {machine.machine_name}",
            body=f"""Dear {booking.farmer_name},

We regret to inform you that your booking request has been REJECTED.

Booking Details:
- Machine: {machine.machine_name}
- Dates: {booking.start_date} to {booking.end_date}
- Booking ID: {booking.booking_id}
- Status: Rejected

Please contact the CHC for more details or to make another booking.

Thank you for your understanding."""
        )
    
    try:
        db.session.commit()
        flash('Booking rejected', 'info')
    except Exception as e:
        db.session.rollback()
        flash(f'Error rejecting booking: {str(e)}', 'danger')
    
    return redirect(url_for('chc.manage_bookings'))

@chc_bp.route('/bookings/handover/<int:booking_id>', methods=['GET', 'POST'])
@login_required_custom
@chc_admin_required
def handover_machine(booking_id):
    """Hand over machine to farmer (start booking)"""
    booking = Booking.query.get_or_404(booking_id)
    
    # Check if booking belongs to current user's CHC
    if booking.chc_id != current_user.chc_id:
        flash('Unauthorized', 'danger')
        return redirect(url_for('chc.manage_bookings'))
    
    if booking.booking_status != 'Approved':
        flash('Only approved bookings can be handed over', 'warning')
        return redirect(url_for('chc.manage_bookings'))
    
    if request.method == 'POST':
        # Update farmer details if provided
        farmer_name = request.form.get('farmer_name', '').strip()
        farmer_contact = request.form.get('farmer_contact', '').strip()
        
        if farmer_name:
            booking.farmer_name = farmer_name
        if farmer_contact:
            booking.farmer_contact = farmer_contact
        
        # Update booking status
        booking.booking_status = 'Active'
        
        # Update machine status
        machine = Machine.query.get(booking.machine_id)
        machine.status = 'In Use'
        machine.last_used_date = datetime.utcnow().date()
        
        try:
            db.session.commit()
            flash('Machine handed over successfully. Booking is now Active.', 'success')
            return redirect(url_for('chc.manage_bookings'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error during handover: {str(e)}', 'danger')
    
    # GET request - show handover form
    return render_template('chc/handover.html', booking=booking)

@chc_bp.route('/bookings/complete/<int:booking_id>', methods=['GET', 'POST'])
@login_required_custom
@chc_admin_required
def complete_booking(booking_id):
    """Complete booking and record usage"""
    booking = Booking.query.get_or_404(booking_id)
    
    # Check if booking belongs to current user's CHC
    if booking.chc_id != current_user.chc_id:
        flash('Unauthorized', 'danger')
        return redirect(url_for('chc.manage_bookings'))
    
    if booking.booking_status != 'Active':
        flash('Only active bookings can be completed', 'warning')
        return redirect(url_for('chc.manage_bookings'))
    
    if request.method == 'POST':
        # Get form data
        usage_date_str = request.form.get('usage_date')
        start_time_str = request.form.get('start_time')
        end_time_str = request.form.get('end_time')
        total_hours = request.form.get('total_usage_hours')
        purpose = request.form.get('purpose', '').strip()
        crop_type = request.form.get('crop_type', '').strip()
        field_area = request.form.get('field_area_covered', '').strip()
        remarks = request.form.get('remarks', '').strip()
        
        # Validation
        if not all([usage_date_str, start_time_str, end_time_str, total_hours]):
            flash('Date, time, and hours are required', 'danger')
            return render_template('chc/record_usage.html', booking=booking)
        
        try:
            usage_date = datetime.strptime(usage_date_str, '%Y-%m-%d').date()
            start_time = datetime.strptime(start_time_str, '%H:%M').time()
            end_time = datetime.strptime(end_time_str, '%H:%M').time()
            total_usage_hours = float(total_hours)
            
            if field_area:
                field_area_covered = float(field_area)
            else:
                field_area_covered = None
                
        except (ValueError, TypeError) as e:
            flash(f'Invalid input: {str(e)}', 'danger')
            return render_template('chc/record_usage.html', booking=booking)
        
        # Create usage record
        usage_record = MachineUsage(
            machine_id=booking.machine_id,
            chc_id=booking.chc_id,
            booking_id=booking.booking_id,
            farmer_name=booking.farmer_name,
            farmer_contact=booking.farmer_contact,
            farmer_aadhar_no=request.form.get('farmer_aadhar_no', '').strip(),
            usage_date=usage_date,
            start_time=start_time,
            end_time=end_time,
            total_usage_hours=total_usage_hours,
            purpose=purpose,
            crop_type=crop_type,
            field_area_covered=field_area_covered,
            remarks=remarks
        )
        
        # Update machine statistics
        machine = Machine.query.get(booking.machine_id)
        machine.total_hours_used = float(machine.total_hours_used) + total_usage_hours
        machine.total_hours_this_month = float(machine.total_hours_this_month) + total_usage_hours
        machine.usage_frequency_per_month += 1
        machine.last_used_date = usage_date
        
        # Calculate average monthly usage
        if machine.purchase_year:
            months_since_purchase = max(1, (datetime.now().year - machine.purchase_year) * 12)
            machine.avg_monthly_usage = float(machine.total_hours_used) / months_since_purchase
        
        # Release machine and complete booking
        machine.status = 'Idle'
        booking.booking_status = 'Completed'
        
        try:
            db.session.add(usage_record)
            db.session.commit()
            flash('Usage recorded and machine released', 'success')
            return redirect(url_for('chc.manage_bookings'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error recording usage: {str(e)}', 'danger')
            return render_template('chc/record_usage.html', booking=booking)
    
    # GET request - show form
    return render_template('chc/record_usage.html', booking=booking)

@chc_bp.route('/machines/<int:machine_id>/details')
@login_required_custom
@chc_admin_required
def machine_details(machine_id):
    """View detailed information about a machine"""
    machine = Machine.query.get_or_404(machine_id)
    
    # Check if machine belongs to current user's CHC
    if machine.chc_id != current_user.chc_id:
        flash('Unauthorized Access', 'danger')
        return redirect(url_for('chc.dashboard'))
    
    # Fetch usage logs for this machine
    usage_logs = MachineUsage.query.filter_by(machine_id=machine_id)\
        .order_by(MachineUsage.usage_date.desc(), MachineUsage.start_time.desc()).all()
    
    # Fetch booking history
    booking_history = Booking.query.filter_by(machine_id=machine_id)\
        .order_by(Booking.start_date.desc()).all()
    
    # Calculate statistics
    total_usage_hours = float(machine.total_hours_used)
    avg_daily_usage = total_usage_hours / max(1, len(usage_logs))
    
    # Get crop distribution
    crop_distribution = {}
    for log in usage_logs:
        if log.crop_type:
            crop_distribution[log.crop_type] = crop_distribution.get(log.crop_type, 0) + float(log.total_usage_hours)
    
    from datetime import timedelta
    
    # Calculate next service date
    if machine.last_serviced_date:
        next_service_date = machine.last_serviced_date + timedelta(days=180)
        days_since_service = (datetime.utcnow().date() - machine.last_serviced_date).days
    else:
        next_service_date = None
        days_since_service = None
    
    return render_template('chc/machine_details.html', 
                         machine=machine, 
                         logs=usage_logs,
                         booking_history=booking_history,
                         total_usage_hours=round(total_usage_hours, 1),
                         avg_daily_usage=round(avg_daily_usage, 1),
                         crop_distribution=crop_distribution,
                         next_service_date=next_service_date,
                         days_since_service=days_since_service)

@chc_bp.route('/usage/history')
@login_required_custom
@chc_admin_required
def usage_history():
    """View all usage history for the CHC"""
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    
    query = MachineUsage.query.filter_by(chc_id=current_user.chc_id)
    
    if date_from:
        try:
            date_from_obj = datetime.strptime(date_from, '%Y-%m-%d').date()
            query = query.filter(MachineUsage.usage_date >= date_from_obj)
        except ValueError:
            flash('Invalid start date format', 'warning')
    
    if date_to:
        try:
            date_to_obj = datetime.strptime(date_to, '%Y-%m-%d').date()
            query = query.filter(MachineUsage.usage_date <= date_to_obj)
        except ValueError:
            flash('Invalid end date format', 'warning')
    
    usage_logs = query.order_by(MachineUsage.usage_date.desc(), MachineUsage.start_time.desc()).all()
    
    # Calculate total hours for the period
    total_hours = sum(float(log.total_usage_hours) for log in usage_logs)
    
    return render_template('chc/usage_history.html', 
                         usage_logs=usage_logs,
                         date_from=date_from,
                         date_to=date_to,
                         total_hours=round(total_hours, 1))

@chc_bp.route('/reports')
@login_required_custom
@chc_admin_required
def reports():
    """Generate reports for the CHC"""
    # Get date range from request or default to current month
    month = request.args.get('month', datetime.now().month)
    year = request.args.get('year', datetime.now().year)
    
    try:
        month = int(month)
        year = int(year)
    except (ValueError, TypeError):
        month = datetime.now().month
        year = datetime.now().year
    
    # Get usage for the selected month
    usage_logs = MachineUsage.query.filter(
        MachineUsage.chc_id == current_user.chc_id,
        extract('month', MachineUsage.usage_date) == month,
        extract('year', MachineUsage.usage_date) == year
    ).all()
    
    # Get machines
    machines = Machine.query.filter_by(chc_id=current_user.chc_id).all()
    
    # Calculate statistics
    total_hours = sum(float(log.total_usage_hours) for log in usage_logs)
    machine_usage = {}
    
    for machine in machines:
        machine_hours = sum(float(log.total_usage_hours) for log in usage_logs 
                           if log.machine_id == machine.machine_id)
        machine_usage[machine.machine_id] = {
            'name': machine.machine_name,
            'hours': machine_hours,
            'percentage': (machine_hours / total_hours * 100) if total_hours > 0 else 0
        }
    
    # Get crop distribution
    crop_distribution = {}
    for log in usage_logs:
        if log.crop_type:
            crop_distribution[log.crop_type] = crop_distribution.get(log.crop_type, 0) + float(log.total_usage_hours)
    
    # Get available months and years for dropdown
    available_months = list(range(1, 13))
    available_years = list(range(2020, datetime.now().year + 1))
    
    return render_template('chc/reports.html',
                         usage_logs=usage_logs,
                         machines=machines,
                         machine_usage=machine_usage,
                         crop_distribution=crop_distribution,
                         total_hours=round(total_hours, 1),
                         month=month,
                         year=year,
                         available_months=available_months,
                         available_years=available_years)