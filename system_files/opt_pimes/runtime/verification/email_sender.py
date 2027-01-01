import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from email.mime.text import MIMEText

# Simple configuration - replace with real credentials or set environment variables
SMTP_HOST = os.getenv('SMTP_HOST', 'smtp.gmail.com')
SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
SMTP_USER = os.getenv('SMTP_USER', 'your_email@gmail.com')
SMTP_PASS = os.getenv('SMTP_PASS', 'app_password')

def send_daily_report(report_path: str, recipient: str) -> None:
    """Send the daily report JSON file as an email attachment.

    Args:
        report_path: Absolute path to the JSON report file.
        recipient: Email address of the recipient.
    """
    # Create the email container
    msg = MIMEMultipart()
    msg['From'] = SMTP_USER
    msg['To'] = recipient
    msg['Subject'] = 'PIMES Daily Report'
    body = MIMEText('Please find attached the daily PIMES report.', 'plain')
    msg.attach(body)

    # Attach the report file
    with open(report_path, 'rb') as f:
        part = MIMEApplication(f.read(), Name=os.path.basename(report_path))
    part['Content-Disposition'] = f'attachment; filename="{os.path.basename(report_path)}"'
    msg.attach(part)

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.send_message(msg)
        print(f"Email sent to {recipient} with report {os.path.basename(report_path)}")
    except Exception as e:
        # Log the error but do not raise to prevent breaking the report generation flow
        print(f"[WARNING] Failed to send email: {e}")
        # Optionally, you could re-raise or handle specific errors
        # For now, we swallow the exception to allow the script to continue
