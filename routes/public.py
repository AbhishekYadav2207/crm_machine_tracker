from flask import Blueprint, render_template, request, flash, redirect, url_for
from models.models import CHC, Machine, Booking, db
from sqlalchemy import or_
from datetime import datetime
from utils.email_utils import send_email

public_bp = Blueprint('public', __name__)

@public_bp.route('/')
def index():
    """Home page for public users"""
    return render_template('public/index.html')

@public_bp.route('/chcs')
def chc_list():
    """List all CHCs with search functionality"""
    query = request.args.get('q', '')
    if query:
        search = f"%{query}%"
        chcs = CHC.query.filter(
            or_(
                CHC.location.ilike(search),
                CHC.pincode.ilike(search),
                CHC.chc_name.ilike(search),
                CHC.state.ilike(search),
                CHC.district.ilike(search)
            )
        ).all()
    else:
        chcs = CHC.query.all()
    
    return render_template('public/chc_list.html', chcs=chcs, query=query)

@public_bp.route('/chc/<int:chc_id>')
def machine_list(chc_id):
    """List machines available at a specific CHC"""
    chc = CHC.query.get_or_404(chc_id)
    machines = Machine.query.filter_by(chc_id=chc_id, status='Idle').all()
    return render_template('public/machine_list.html', chc=chc, machines=machines)

@public_bp.route('/book/<int:machine_id>', methods=['GET', 'POST'])
def book_machine(machine_id):
    """Book a machine (public booking form)"""
    machine = Machine.query.get_or_404(machine_id)
    chc = CHC.query.get(machine.chc_id)
    
    if request.method == 'POST':
        start_date_str = request.form.get('start_date')
        end_date_str = request.form.get('end_date')
        farmer_name = request.form.get('farmer_name')
        farmer_contact = request.form.get('farmer_contact')
        farmer_email = request.form.get('farmer_email')

        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            
            if start_date < datetime.utcnow().date():
                flash('Start date cannot be in the past.', 'danger')
                return render_template('public/booking_form.html', machine=machine)
            
            if end_date < start_date:
                flash('End date must be after start date.', 'danger')
                return render_template('public/booking_form.html', machine=machine)
                
        except ValueError:
            flash('Invalid date format. Please try again.', 'danger')
            return render_template('public/booking_form.html', machine=machine)

        # Check for existing overlapping bookings
        overlapping_booking = Booking.query.filter(
            Booking.machine_id == machine_id,
            Booking.booking_status.in_(['Pending', 'Approved', 'Active']),
            Booking.start_date <= end_date,
            Booking.end_date >= start_date
        ).first()
        
        if overlapping_booking:
            flash('This machine is already booked for the selected dates. Please choose different dates.', 'danger')
            return render_template('public/booking_form.html', machine=machine)

        new_booking = Booking(
            chc_id=machine.chc_id,
            machine_id=machine.machine_id,
            booking_date=datetime.utcnow().date(),
            start_date=start_date,
            end_date=end_date,
            booking_status='Pending',
            farmer_name=farmer_name,
            farmer_contact=farmer_contact,
            farmer_email=farmer_email
        )
        
        try:
            db.session.add(new_booking)
            db.session.commit()
            
            # Notify Farmer via Email
            send_email(
                to_email=farmer_email,
                subject=f"Booking Request Received - {machine.machine_name}",
                body=f"Dear {farmer_name},\n\nYour booking request for {machine.machine_name} at {chc.chc_name} has been received.\n\nBooking Details:\n- Machine: {machine.machine_name} ({machine.machine_code})\n- CHC: {chc.chc_name}, {chc.location}\n- Dates: {start_date} to {end_date}\n- Status: Pending Approval\n- Reference ID: {new_booking.booking_id}\n\nYou will receive another email once the CHC Admin reviews your request.\n\nThank you for using our service."
            )
            
            # Notify CHC Admin (if email exists)
            if chc.email:
                send_email(
                    to_email=chc.email,
                    subject=f"New Booking Request - {machine.machine_name}",
                    body=f"New booking request received:\n\n- Machine: {machine.machine_name}\n- Farmer: {farmer_name}\n- Contact: {farmer_contact}\n- Dates: {start_date} to {end_date}\n- Booking ID: {new_booking.booking_id}\n\nPlease log in to approve or reject this request."
                )
            
            flash('Booking request submitted successfully! You will receive an email confirmation.', 'success')
            return render_template('public/booking_success.html', booking=new_booking, chc=chc, machine=machine)
            
        except Exception as e:
            db.session.rollback()
            flash(f'An error occurred: {str(e)}', 'danger')
            return render_template('public/booking_form.html', machine=machine)

    return render_template('public/booking_form.html', machine=machine, chc=chc)