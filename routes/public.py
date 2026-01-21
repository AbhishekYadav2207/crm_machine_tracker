from flask import Blueprint, render_template, request, flash, redirect, url_for
from models import CHC, Machine, Booking, db
from sqlalchemy import or_
from datetime import datetime
from utils import send_email

public_bp = Blueprint('public', __name__)

@public_bp.route('/')
def index():
    return render_template('public/index.html')

@public_bp.route('/chcs')
def chc_list():
    query = request.args.get('q', '')
    if query:
        search = f"%{query}%"
        chcs = CHC.query.filter(
            or_(
                CHC.location.ilike(search),
                CHC.pincode.ilike(search),
                CHC.chc_name.ilike(search)
            )
        ).all()
    else:
        chcs = CHC.query.all()
    return render_template('public/chc_list.html', chcs=chcs, query=query)

@public_bp.route('/chc/<int:chc_id>')
def machine_list(chc_id):
    chc = CHC.query.get_or_404(chc_id)
    machines = Machine.query.filter_by(chc_id=chc_id).all()
    return render_template('public/machine_list.html', chc=chc, machines=machines)

@public_bp.route('/book/<int:machine_id>', methods=['GET', 'POST'])
def book_machine(machine_id):
    machine = Machine.query.get_or_404(machine_id)
    
    if request.method == 'POST':
        start_date_str = request.form.get('start_date')
        end_date_str = request.form.get('end_date')
        farmer_name = request.form.get('farmer_name')
        farmer_contact = request.form.get('farmer_contact')
        farmer_email = request.form.get('farmer_email')

        try:
             start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
             end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        except ValueError:
             flash('Invalid date format. Please try again.', 'danger')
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
        
        db.session.add(new_booking)
        db.session.commit()
        
        # Notify Farmer via Email
        send_email(
            to_email=farmer_email,
            subject=f"Booking Request Received - {machine.machine_name}",
            body=f"Dear {farmer_name},\n\nYour booking request for {machine.machine_name} at {machine.chc.chc_name} has been received.\n\nDates: {start_date} to {end_date}\nStatus: Pending Approval\n\nYou will receive another email once the CHC Admin reviews your request."
        )

        return render_template('public/booking_success.html', booking=new_booking)

    return render_template('public/booking_form.html', machine=machine)
