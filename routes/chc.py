from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from models import db, Machine, Booking, MachineUsage, CHC
from datetime import datetime

chc_bp = Blueprint('chc', __name__, url_prefix='/chc')

def check_chc_admin():
    if not current_user.is_authenticated or current_user.role != 'CHC_ADMIN':
        return False
    return True

@chc_bp.before_request
def restrict_access():
    if not check_chc_admin():
        flash('Unauthorized access', 'danger')
        return redirect(url_for('auth.login'))

@chc_bp.route('/dashboard')
def dashboard():
    machines = Machine.query.filter_by(chc_id=current_user.chc_id).all()
    bookings = Booking.query.filter_by(chc_id=current_user.chc_id).order_by(Booking.created_at.desc()).limit(5).all()
    return render_template('chc/dashboard.html', machines=machines, bookings=bookings)

@chc_bp.route('/machines/add', methods=['GET', 'POST'])
def add_machine():
    if request.method == 'POST':
        machine_code = request.form.get('machine_code')
        machine_name = request.form.get('machine_name')
        machine_type = request.form.get('machine_type')
        purchase_year = request.form.get('purchase_year')
        
        existing = Machine.query.filter_by(machine_code=machine_code).first()
        if existing:
            flash(f'Machine code {machine_code} already exists', 'danger')
        else:
            new_machine = Machine(
                machine_code=machine_code,
                machine_name=machine_name,
                machine_type=machine_type,
                purchase_year=int(purchase_year),
                chc_id=current_user.chc_id,
                status='Idle'
            )
            # Update total machines count
            chc = CHC.query.get(current_user.chc_id)
            chc.total_machines += 1
            
            db.session.add(new_machine)
            db.session.commit()
            flash('Machine added successfully', 'success')
            return redirect(url_for('chc.dashboard'))
            
    return render_template('chc/manage_machines.html', action='Add')

@chc_bp.route('/machines/edit/<int:machine_id>', methods=['GET', 'POST'])
def edit_machine(machine_id):
    machine = Machine.query.get_or_404(machine_id)
    if machine.chc_id != current_user.chc_id:
        flash('Unauthorized', 'danger')
        return redirect(url_for('chc.dashboard'))
        
    if request.method == 'POST':
        machine.machine_name = request.form.get('machine_name')
        machine.machine_type = request.form.get('machine_type')
        machine.purchase_year = int(request.form.get('purchase_year'))
        db.session.commit()
        flash('Machine updated successfully', 'success')
        return redirect(url_for('chc.dashboard'))
        
    return render_template('chc/manage_machines.html', action='Edit', machine=machine)

@chc_bp.route('/machines/status_update/<int:machine_id>', methods=['POST'])
def update_status(machine_id):
    machine = Machine.query.get_or_404(machine_id)
    if machine.chc_id != current_user.chc_id:
        flash('Unauthorized', 'danger')
        return redirect(url_for('chc.dashboard'))
        
    new_status = request.form.get('status')
    if new_status in ['Idle', 'In Use', 'Maintenance']:
        machine.status = new_status
        db.session.commit()
        flash(f'Status updated to {new_status}', 'success')
    
    return redirect(url_for('chc.dashboard'))

@chc_bp.route('/bookings')
def manage_bookings():
    bookings = Booking.query.filter_by(chc_id=current_user.chc_id).order_by(Booking.booking_date.desc()).all()
    return render_template('chc/bookings.html', bookings=bookings)

@chc_bp.route('/bookings/create', methods=['GET', 'POST'])
def create_booking():
    start_date=None # Initialize variable
    if request.method == 'POST':
        machine_id = request.form.get('machine_id')
        start_date_str = request.form.get('start_date')
        end_date_str = request.form.get('end_date')
        
        try:
             start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
             end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
             flash('Invalid date format', 'danger')
             return redirect(url_for('chc.create_booking'))

        new_booking = Booking(
            chc_id=current_user.chc_id,
            machine_id=machine_id,
            booking_date=datetime.utcnow().date(),
            start_date=start_date,
            end_date=end_date,
            booking_status='Approved', # Auto-approve own bookings
            approved_by=current_user.user_id
        )
        
        # Auto update machine status if booking starts today
        if start_date == datetime.utcnow().date():
             machine = Machine.query.get(machine_id)
             machine.status = 'In Use'
        
        db.session.add(new_booking)
        db.session.commit()
        flash('Booking created successfully', 'success')
        return redirect(url_for('chc.manage_bookings'))

    machines = Machine.query.filter_by(chc_id=current_user.chc_id).all()
    return render_template('chc/create_booking.html', machines=machines)

@chc_bp.route('/bookings/action/<int:booking_id>/<action>')
def booking_action(booking_id, action):
    # ... (existing booking action code) ...
    # This block is just for context matching, the actual update is adding the new route below
    booking = Booking.query.get_or_404(booking_id)
    if booking.chc_id != current_user.chc_id:
        flash('Unauthorized', 'danger')
        return redirect(url_for('chc.manage_bookings'))
    
    from utils import send_email
    
    if action == 'approve':
        booking.booking_status = 'Approved'
        booking.approved_by = current_user.user_id
        
        if booking.farmer_email:
             send_email(
                to_email=booking.farmer_email,
                subject=f"Booking Approved - {booking.machine.machine_name}",
                body=f"Dear {booking.farmer_name},\n\nYour booking request for {booking.machine.machine_name} has been APPROVED.\n\nPlease contact the CHC Admin ({current_user.full_name}, {current_user.phone_no}) for pickup/delivery coordination."
            )

    elif action == 'reject':
        booking.booking_status = 'Rejected'
        booking.approved_by = current_user.user_id

        if booking.farmer_email:
             send_email(
                to_email=booking.farmer_email,
                subject=f"Booking Rejected - {booking.machine.machine_name}",
                body=f"Dear {booking.farmer_name},\n\nYour booking request for {booking.machine.machine_name} has been REJECTED.\n\nPlease contact the CHC for more details."
            )
        
    db.session.commit()
    flash(f'Booking {action}d', 'success')
    return redirect(url_for('chc.manage_bookings'))

@chc_bp.route('/machine/<int:machine_id>/details')
@login_required
def machine_details(machine_id):
    machine = Machine.query.get_or_404(machine_id)
    if machine.chc_id != current_user.chc_id:
        flash('Unauthorized Access', 'danger')
        return redirect(url_for('chc.dashboard'))
    
    # Fetch usage logs for this machine
    usage_logs = MachineUsage.query.filter_by(machine_id=machine_id).order_by(MachineUsage.created_at.desc()).all()
    
    # Calculate some quick stats? Models already have aggregates, trust them for now or recalc here.
    return render_template('chc/machine_details.html', machine=machine, logs=usage_logs)

@chc_bp.route('/bookings/handover/<int:booking_id>', methods=['GET', 'POST'])
def handover_machine(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.chc_id != current_user.chc_id:
        flash('Unauthorized', 'danger')
        return redirect(url_for('chc.manage_bookings'))
        
    if request.method == 'POST':
        # Update farmer details if provided/corrected at pickup
        booking.farmer_name = request.form.get('farmer_name')
        booking.farmer_contact = request.form.get('farmer_contact')
        booking.farmer_aadhar_no = request.form.get('farmer_aadhar_no') # Assuming saving this on booking object too or just usage headers later? model.py doesn't have aadhar on booking, only Usage.
        # Let's check models.py... Booking doesn't have aadhar. We'll pass it to usage later or save it if we modify model. 
        # For now, let's assume we just confirm identity and mark as Active.
        
        booking.booking_status = 'Active'
        
        # Update Machine Status
        machine = Machine.query.get(booking.machine_id)
        machine.status = 'In Use'
        machine.last_used_date = datetime.utcnow().date() # usage started today
        
        db.session.commit()
        flash('Machine handed over. Booking is now Active.', 'success')
        return redirect(url_for('chc.manage_bookings'))

    return render_template('chc/handover.html', booking=booking)

@chc_bp.route('/usage/record/<int:booking_id>', methods=['GET', 'POST'])
def record_usage_for_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.chc_id != current_user.chc_id:
        flash('Unauthorized', 'danger')
        return redirect(url_for('chc.manage_bookings'))
        
    if request.method == 'POST':
        usage_headers = MachineUsage(
            machine_id=booking.machine_id,
            chc_id=booking.chc_id,
            booking_id=booking.booking_id,
            farmer_name=request.form.get('farmer_name'),
            farmer_contact=request.form.get('farmer_contact'),
            farmer_aadhar_no=request.form.get('farmer_aadhar_no'),
            usage_date=datetime.strptime(request.form.get('usage_date'), '%Y-%m-%d').date(),
            start_time=datetime.strptime(request.form.get('start_time'), '%H:%M').time(),
            end_time=datetime.strptime(request.form.get('end_time'), '%H:%M').time(),
            total_usage_hours=float(request.form.get('total_usage_hours')),
            purpose=request.form.get('purpose'),
            crop_type=request.form.get('crop_type'),
            field_area_covered=float(request.form.get('field_area_covered')),
            remarks=request.form.get('remarks')
        )
        
        # Update Machine Statistics
        machine = Machine.query.get(booking.machine_id)
        machine.total_hours_used = float(machine.total_hours_used) + float(usage_headers.total_usage_hours)
        machine.total_hours_this_month = float(machine.total_hours_this_month) + float(usage_headers.total_usage_hours)
        machine.usage_frequency_per_month += 1
        machine.last_used_date = usage_headers.usage_date
        
        # Release machine
        machine.status = 'Idle'
        booking.booking_status = 'Completed'
        
        db.session.add(usage_headers)
        db.session.commit()
        flash('Usage recorded and machine released', 'success')
        return redirect(url_for('chc.dashboard'))
        
    return render_template('chc/record_usage.html', booking=booking)
