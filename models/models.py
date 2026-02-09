from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class CHC(db.Model):
    __tablename__ = 'chc'
    chc_id = db.Column(db.Integer, primary_key=True)
    chc_name = db.Column(db.String(100), nullable=False)
    state = db.Column(db.String(50), nullable=True)
    district = db.Column(db.String(50), nullable=True)
    location = db.Column(db.String(100), nullable=False)
    pincode = db.Column(db.String(10), nullable=False)
    admin_name = db.Column(db.String(100), nullable=False)
    contact_number = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    total_machines = db.Column(db.Integer, default=0)

    machines = db.relationship('Machine', backref='chc', lazy=True, cascade='all, delete-orphan')
    users = db.relationship('User', backref='chc', lazy=True, cascade='all, delete-orphan')
    bookings = db.relationship('Booking', backref='chc', lazy=True, cascade='all, delete-orphan')

class Machine(db.Model):
    __tablename__ = 'machine'
    machine_id = db.Column(db.Integer, primary_key=True)
    machine_code = db.Column(db.String(50), unique=True, nullable=False)
    machine_name = db.Column(db.String(100), nullable=False)
    machine_type = db.Column(db.String(50), nullable=False)
    purchase_year = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), default='Idle')  # Idle, In Use, Maintenance
    chc_id = db.Column(db.Integer, db.ForeignKey('chc.chc_id'), nullable=False)
    
    total_hours_used = db.Column(db.Numeric(10, 2), default=0.0)
    total_hours_this_month = db.Column(db.Numeric(10, 2), default=0.0)
    avg_monthly_usage = db.Column(db.Numeric(10, 2), default=0.0)
    usage_frequency_per_month = db.Column(db.Integer, default=0)
    last_used_date = db.Column(db.Date, nullable=True)
    last_serviced_date = db.Column(db.Date, nullable=True)

    bookings = db.relationship('Booking', backref='machine', lazy=True, cascade='all, delete-orphan')
    usages = db.relationship('MachineUsage', backref='machine', lazy=True, cascade='all, delete-orphan')

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    user_id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # CHC_ADMIN, GOVT_ADMIN
    chc_id = db.Column(db.Integer, db.ForeignKey('chc.chc_id'), nullable=True)
    email = db.Column(db.String(120), nullable=True)
    phone_no = db.Column(db.String(20), nullable=True)
    designation = db.Column(db.String(50), nullable=True)
    last_login = db.Column(db.DateTime, nullable=True)
    is_active = db.Column(db.Boolean, default=True)

    def get_id(self):
        return str(self.user_id)

class Booking(db.Model):
    __tablename__ = 'booking'
    booking_id = db.Column(db.Integer, primary_key=True)
    chc_id = db.Column(db.Integer, db.ForeignKey('chc.chc_id'), nullable=False)
    machine_id = db.Column(db.Integer, db.ForeignKey('machine.machine_id'), nullable=False)
    booking_date = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    booking_status = db.Column(db.String(20), default='Pending')  # Pending, Approved, Rejected, Completed, Active
    approved_by = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=True)
    
    # Farmer Details for Public Booking
    farmer_name = db.Column(db.String(100), nullable=True)
    farmer_contact = db.Column(db.String(20), nullable=True)
    farmer_email = db.Column(db.String(120), nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    usages = db.relationship('MachineUsage', backref='booking', lazy=True, cascade='all, delete-orphan')

class MachineUsage(db.Model):
    __tablename__ = 'machine_usage'
    usage_id = db.Column(db.Integer, primary_key=True)
    machine_id = db.Column(db.Integer, db.ForeignKey('machine.machine_id'), nullable=False)
    chc_id = db.Column(db.Integer, db.ForeignKey('chc.chc_id'), nullable=False)
    booking_id = db.Column(db.Integer, db.ForeignKey('booking.booking_id'), nullable=True)
    farmer_name = db.Column(db.String(100), nullable=False)
    farmer_contact = db.Column(db.String(20), nullable=False)
    farmer_aadhar_no = db.Column(db.String(20), nullable=True)
    usage_date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    total_usage_hours = db.Column(db.Numeric(5, 2), nullable=False)
    purpose = db.Column(db.String(200), nullable=True)
    crop_type = db.Column(db.String(50), nullable=True)
    field_area_covered = db.Column(db.Numeric(10, 2), nullable=True)  # in acres/hectares
    remarks = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
