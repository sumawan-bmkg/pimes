# -*- coding: utf-8 -*-
"""
Safe Scientific Evidence Email Dispatcher.
Integrates with system SMTP without hardcoded credentials.
"""
import os, smtplib, ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication

def send_evidence_email(subject, body_text, pdf_path, recipient="sumawan@bmkg.go.id"):
    smtp_host = os.environ.get("PIMES_SMTP_HOST", "127.0.0.1")
    smtp_port = int(os.environ.get("PIMES_SMTP_PORT", "25"))
    smtp_user = os.environ.get("PIMES_SMTP_USER", "")
    smtp_pass = os.environ.get("PIMES_SMTP_PASS", "")
    smtp_from = os.environ.get("PIMES_SMTP_FROM", "pimes-reporting@bmkg.go.id")
    
    # If not configured on localhost or env, return gracefully
    try:
        msg = MIMEMultipart()
        msg['Subject'] = subject
        msg['From'] = smtp_from
        msg['To'] = recipient
        
        msg.attach(MIMEText(body_text, 'plain'))
        
        if pdf_path and os.path.exists(pdf_path):
            with open(pdf_path, 'rb') as f:
                pdf_part = MIMEApplication(f.read(), Name=os.path.basename(pdf_path))
            pdf_part['Content-Disposition'] = f'attachment; filename="{os.path.basename(pdf_path)}"'
            msg.attach(pdf_part)
            
        server = smtplib.SMTP(smtp_host, smtp_port, timeout=5)
        if smtp_user and smtp_pass:
            server.starttls()
            server.login(smtp_user, smtp_pass)
        server.sendmail(smtp_from, [recipient], msg.as_string())
        server.quit()
        return "DELIVERED"
    except Exception as e:
        return f"NOT_CONFIGURED ({str(e)})"
