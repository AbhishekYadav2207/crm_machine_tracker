import logging
from typing import Optional

# Configure logging to simulate email sending
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('email_sender')

def send_email(to_email: str, subject: str, body: str, from_email: Optional[str] = None) -> bool:
    """
    Simulates sending an email by logging it.
    In a real production environment, this would use smtplib or Flask-Mail.
    
    Args:
        to_email: Recipient email address
        subject: Email subject
        body: Email body content
        from_email: Sender email address (optional)
    
    Returns:
        bool: True if simulated successfully
    """
    if not to_email:
        logger.warning("Attempted to send email but no recipient address provided.")
        return False
    
    if not from_email:
        from_email = "noreply@agricultural-machinery.gov.in"
    
    email_content = f"""
    --------------------------------------------------
    [EMAIL SIMULATION - DO NOT SEND IN PRODUCTION]
    From: {from_email}
    To: {to_email}
    Subject: {subject}
    
    {body}
    --------------------------------------------------
    """
    
    logger.info(f"Email sent to {to_email}: {subject}")
    print(email_content)  # Also print to stdout for visibility in terminal
    
    # In production, you would:
    # 1. Use Flask-Mail or smtplib
    # 2. Add HTML formatting
    # 3. Handle attachments
    # 4. Use email templates
    # 5. Implement retry logic
    # 6. Log to a proper email log database
    
    return True

def send_booking_confirmation(booking, machine, chc):
    """Send booking confirmation email to farmer"""
    subject = f"Booking Confirmation - {machine.machine_name}"
    
    body = f"""Dear {booking.farmer_name},

Thank you for booking agricultural machinery through our system.

Booking Details:
- Booking ID: {booking.booking_id}
- Machine: {machine.machine_name} ({machine.machine_code})
- CHC: {chc.chc_name}
- Location: {chc.location}, {chc.district}, {chc.state}
- Booking Dates: {booking.start_date} to {booking.end_date}
- Status: {booking.booking_status}

Contact Information:
- CHC Admin: {chc.admin_name}
- CHC Contact: {chc.contact_number}
- CHC Email: {chc.email}

Important Notes:
1. Please bring valid ID proof when collecting the machine
2. Ensure you have the necessary agricultural permits if required
3. Contact the CHC if you need to modify or cancel your booking

Thank you for using our agricultural machinery rental service.

Best regards,
Agricultural Machinery Management System
Government of India
"""
    
    return send_email(booking.farmer_email, subject, body)

def send_booking_status_update(booking, machine, chc, status):
    """Send booking status update email"""
    if status == 'Approved':
        subject = f"Booking Approved - {machine.machine_name}"
        status_msg = "APPROVED"
        additional_info = f"""
Please contact the CHC Admin to arrange pickup/delivery:
- Name: {chc.admin_name}
- Contact: {chc.contact_number}
"""
    elif status == 'Rejected':
        subject = f"Booking Rejected - {machine.machine_name}"
        status_msg = "REJECTED"
        additional_info = """
Please contact the CHC for more information or to make another booking.
"""
    elif status == 'Completed':
        subject = f"Booking Completed - {machine.machine_name}"
        status_msg = "COMPLETED"
        additional_info = """
Thank you for using our service. We hope the machinery served your needs well.
"""
    else:
        subject = f"Booking Update - {machine.machine_name}"
        status_msg = status
        additional_info = ""
    
    body = f"""Dear {booking.farmer_name},

Your booking status has been updated.

Booking Details:
- Booking ID: {booking.booking_id}
- Machine: {machine.machine_name}
- CHC: {chc.chc_name}
- Dates: {booking.start_date} to {booking.end_date}
- New Status: {status_msg}

{additional_info}

If you have any questions, please contact the CHC at {chc.contact_number}.

Best regards,
Agricultural Machinery Management System
"""
    
    return send_email(booking.farmer_email, subject, body)

def send_maintenance_notification(machine, chc, issue_description):
    """Send maintenance notification to CHC admin"""
    subject = f"Maintenance Required - {machine.machine_name}"
    
    body = f"""Maintenance Notification

Machine Details:
- Name: {machine.machine_name}
- Code: {machine.machine_code}
- Type: {machine.machine_type}
- CHC: {chc.chc_name}
- Current Status: {machine.status}

Issue Description:
{issue_description}

Total Hours Used: {float(machine.total_hours_used):.1f} hours
Last Serviced: {machine.last_serviced_date or 'Never'}

Action Required:
Please schedule maintenance for this machine as soon as possible.

Regards,
System Notification
"""
    
    # Send to CHC email if available
    if chc.email:
        return send_email(chc.email, subject, body)
    return False

def send_system_notification(to_email, subject, message):
    """Send general system notification"""
    body = f"""System Notification

{message}

---
This is an automated message from the Agricultural Machinery Management System.
Please do not reply to this email.
"""
    
    return send_email(to_email, subject, body)