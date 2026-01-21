import json
import random
from datetime import datetime, timedelta, date, time
from decimal import Decimal
from faker import Faker
from app import app, db
from models import CHC, Machine, User, Booking, MachineUsage
from werkzeug.security import generate_password_hash

fake = Faker('en_IN')

def seed():
    with app.app_context():
        print("Flushing database...")
        db.drop_all()
        db.create_all()

        print("Creating CHCs...")
        chc_data = [
            {"name": "Karnal Agro Solutions", "state": "Haryana", "district": "Karnal", "loc": "Village Bastara, Karnal", "pin": "132001", "admin": "Rajesh Kumar", "machines": 5},
            {"name": "Punjab Green Fields", "state": "Punjab", "district": "Ludhiana", "loc": "Samrala, Ludhiana", "pin": "141114", "admin": "Gurpreet Singh", "machines": 8},
            {"name": "Hisar Farm Tech", "state": "Haryana", "district": "Hisar", "loc": "Adampur, Hisar", "pin": "125052", "admin": "Suresh Verma", "machines": 3},
            {"name": "Patiala Crop Care", "state": "Punjab", "district": "Patiala", "loc": "Nabha, Patiala", "pin": "147201", "admin": "Harman Deep", "machines": 6},
            {"name": "Ambala Agri Hub", "state": "Haryana", "district": "Ambala", "loc": "Barara, Ambala", "pin": "133201", "admin": "Vikrant Sharma", "machines": 7},
            {"name": "Sangrur Soil Savers", "state": "Punjab", "district": "Sangrur", "loc": "Sunam, Sangrur", "pin": "148028", "admin": "Daljeet Kaur", "machines": 4},
        ]

        chcs = []
        for d in chc_data:
            chc = CHC(
                chc_name=d["name"],
                state=d["state"],
                district=d["district"],
                location=d["loc"],
                pincode=d["pin"],
                admin_name=d["admin"],
                contact_number=fake.phone_number(),
                email=f"{d['district'].lower()}_chc@example.com",
                total_machines=d["machines"]
            )
            chcs.append(chc)
        
        db.session.add_all(chcs)
        db.session.commit()

        print("Creating Users...")
        users = []
        # Create Admins for each CHC
        for chc in chcs:
            username = f"admin_{chc.district.lower()}"
            user = User(
                full_name=chc.admin_name,
                username=username,
                password_hash=generate_password_hash("password123"),
                role="CHC_ADMIN",
                chc_id=chc.chc_id,
                email=chc.email,
                phone_no=chc.contact_number,
                designation="CHC Manager"
            )
            users.append(user)

        # Govt Admin
        govt_user = User(
            full_name="District Agriculture Officer",
            username="govt_admin",
            password_hash=generate_password_hash("admin123"),
            role="GOVT_ADMIN",
            email="dao@gov.in",
            designation="DAO"
        )
        users.append(govt_user)
        
        db.session.add_all(users)
        db.session.commit()

        print("Creating Machines and Usages...")
        machines = []
        usages = []
        bookings = []
        
        machine_types = ["Super Seeder", "Happy Seeder", "Mulcher", "Baler", "Rotavator", "Laser Leveler"]
        
        # Date range for history (past 90 days)
        end_date_hist = datetime.utcnow().date()
        start_date_hist = end_date_hist - timedelta(days=90)

        for chc in chcs:
            for i in range(chc.total_machines):
                m_type = random.choice(machine_types)
                # Determine status slightly randomly but kept simple
                status = "Idle"
                r_status = random.random()
                if r_status < 0.2: status = "In Use"
                elif r_status < 0.25: status = "Maintenance"

                machine = Machine(
                    machine_code=f"HR-{chc.district[:2].upper()}-{random.randint(1000, 9999)}",
                    machine_name=f"{m_type} {i+1}",
                    machine_type=m_type,
                    purchase_year=random.randint(2018, 2024),
                    status=status,
                    chc_id=chc.chc_id,
                    total_hours_used=0, # Will calculate
                    total_hours_this_month=0,
                    avg_monthly_usage=0,
                    usage_frequency_per_month=0,
                    last_used_date=None
                )
                db.session.add(machine)
                db.session.flush() # get ID
                machines.append(machine)

                # Generate Usages
                # Assume machine is used every few days
                curr_date = start_date_hist
                total_hours_lifetime = 0
                total_hours_month = 0
                usages_month_count = 0
                
                last_used = None

                while curr_date <= end_date_hist:
                    # 40% chance of being used on a given day
                    if random.random() < 0.4:
                        hours = round(random.uniform(2.0, 10.0), 2)
                        
                        # Time slots
                        start_hour = random.randint(6, 14)
                        start_time_obj = time(start_hour, 0)
                        # end time doesn't necessarily track perfectly with hours for simplicity here, 
                        # but let's make it consistent for the record
                        end_time_obj = (datetime.combine(date.today(), start_time_obj) + timedelta(hours=hours)).time()

                        usage = MachineUsage(
                            machine_id=machine.machine_id,
                            chc_id=chc.chc_id,
                            booking_id=None, # Historical usage might not have linked booking in this simple seed
                            farmer_name=fake.name(),
                            farmer_contact=fake.phone_number(),
                            farmer_aadhar_no=fake.aadhaar_id() if hasattr(fake, 'aadhaar_id') else f"{random.randint(1000,9999)}{random.randint(1000,9999)}{random.randint(1000,9999)}",
                            usage_date=curr_date,
                            start_time=start_time_obj,
                            end_time=end_time_obj,
                            total_usage_hours=hours,
                            purpose="Crop Residue Management",
                            crop_type=random.choice(["Wheat", "Paddy", "Mustard"]),
                            field_area_covered=round(hours * 1.5, 2), # approx
                            remarks=fake.sentence(),
                            created_at=datetime.combine(curr_date, time(18, 0)) # entered in evening
                        )
                        usages.append(usage)
                        
                        total_hours_lifetime += hours
                        last_used = curr_date
                        
                        # Check if this date is in current month (assume UTC now)
                        if curr_date.month == end_date_hist.month and curr_date.year == end_date_hist.year:
                            total_hours_month += hours
                            usages_month_count += 1
                                    
                    curr_date += timedelta(days=1)

                # Update Machine aggregates
                machine.total_hours_used = total_hours_lifetime
                machine.total_hours_this_month = total_hours_month
                machine.usage_frequency_per_month = usages_month_count
                # Avg monthly usage: Total / 3 months approx
                machine.avg_monthly_usage = round(total_hours_lifetime / 3, 2)
                machine.last_used_date = last_used

                # If status is "In Use", make sure there is a usage TODAY or very recent
                if status == "In Use":
                    machine.last_used_date = end_date_hist

        db.session.add_all(usages)
        db.session.commit()

        print("Creating Future/Active Bookings...")
        # Add some future bookings
        for i in range(10):
            m = random.choice(machines)
            start_d = end_date_hist + timedelta(days=random.randint(1, 10))
            end_d = start_d + timedelta(days=random.randint(1, 3))
            
            b = Booking(
                chc_id=m.chc_id,
                machine_id=m.machine_id,
                booking_date=end_date_hist,
                start_date=start_d,
                end_date=end_d,
                booking_status=random.choice(['Pending', 'Approved']),
                farmer_name=fake.name(),
                farmer_contact=fake.phone_number(),
                farmer_email=fake.email()
            )
            bookings.append(b)
        
        db.session.add_all(bookings)
        db.session.commit()
        
        print("Exporting data to seeded_data_reference.json...")
        export_data = {
            "generated_at": str(datetime.now()),
            "chcs": [
                {
                    "name": c.chc_name, 
                    "id": c.chc_id, 
                    "machines": [
                        {
                            "name": m.machine_name,
                            "id": m.machine_id,
                            "total_hours": float(m.total_hours_used),
                            "status": m.status
                        } for m in Machine.query.filter_by(chc_id=c.chc_id).all()
                    ]
                } for c in CHC.query.all()
            ]
        }
        
        with open('seeded_data_reference.json', 'w') as f:
            json.dump(export_data, f, indent=4)

        print("Database populated successfully!")

if __name__ == "__main__":
    seed()
