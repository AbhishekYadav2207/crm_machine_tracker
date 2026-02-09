import logging

# Configure logging to simulate email sending
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('email_sender')

def send_email(to_email, subject, body):
    """
    Simulates sending an email by logging it.
    In a real production environment, this would use smtplib or Flask-Mail.
    """
    if not to_email:
        logger.warning("Attempted to send email but no recipient address provided.")
        return

    email_content = f"""
    --------------------------------------------------
    [EMAIL SIMULATION]
    To: {to_email}
    Subject: {subject}
    
    {body}
    --------------------------------------------------
    """
    logger.info(email_content)
    print(email_content) # Also print to stdout for visibility in terminal
