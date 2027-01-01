# -*- coding: utf-8 -*-
"""
PIMES V9.5-R — Official Email Delivery Engine
"""
import sys, os, json, time, smtplib, hashlib
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication

LEDGER_PATH = "/opt/pimes/runtime/verification/data/email_delivery_ledger.json"
os.makedirs(os.path.dirname(LEDGER_PATH), exist_ok=True)

def load_env_if_needed():
    secrets_file = "/opt/pimes/secrets/pimes_secrets.env"
    if os.path.exists(secrets_file):
        with open(secrets_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    if k.strip() not in os.environ:
                        os.environ[k.strip()] = v.strip()

load_env_if_needed()

def load_ledger():
    if os.path.exists(LEDGER_PATH):
        try:
            with open(LEDGER_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_ledger(ledger):
    with open(LEDGER_PATH, "w", encoding="utf-8") as f:
        json.dump(ledger, f, indent=2)

def is_already_delivered(event_id, report_type):
    ledger = load_ledger()
    entry = ledger.get(f"{event_id}::{report_type}")
    return entry is not None and entry.get("delivery_status") == "SUCCESS"

def mask_recipient(email_str):
    parts = email_str.split("@")
    if len(parts) == 2:
        return f"{parts[0][:1]}***@{parts[1]}"
    return "******"

def send_event_email(ctx, html_body, text_body, subject_title, attachments=None, dry_run=False):
    load_env_if_needed()
    event_id = ctx['bmkg_event_id']
    report_type = "FORMAL_WARNING" if not ctx.get('is_historical', True) and "WARNING" in ctx.get('system_state', '') else ("WATCH" if "WATCH" in ctx.get('system_state', '') else "HISTORICAL_RECON")
    
    # 1. Idempotency Check
    if is_already_delivered(event_id, report_type):
        return {
            "event_id": event_id,
            "report_type": report_type,
            "delivery_status": "SKIPPED_ALREADY_SENT",
            "message": f"Event {event_id} already delivered for report type {report_type}"
        }
        
    # 2. Config & Provider Resolution
    smtp_host = os.getenv("PIMES_SMTP_HOST", "").strip()
    smtp_port = int(os.getenv("PIMES_SMTP_PORT", "587"))
    smtp_user = os.getenv("PIMES_SMTP_USER", "").strip()
    smtp_pass = os.getenv("PIMES_SMTP_PASSWORD", "").strip()
    smtp_pass_clean = smtp_pass.replace(" ", "") if smtp_pass else ""
    use_tls = os.getenv("PIMES_SMTP_USE_TLS", "true").lower() == "true"
    mail_from = os.getenv("PIMES_EMAIL_FROM", "pimesproject@gmail.com").strip()
    recipients_str = os.getenv("PIMES_EMAIL_RECIPIENTS", "ntb197801@gmail.com").strip()
    recipients = [r.strip() for r in recipients_str.split(",") if r.strip()]
    
    msg_hash = hashlib.sha256(html_body.encode('utf-8')).hexdigest()
    
    # 3. Construct Multipart MIME Message
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject_title
    msg["From"] = mail_from
    msg["To"] = ", ".join(recipients)
    msg["X-PIMES-Event-ID"] = event_id
    msg["X-PIMES-Report-Type"] = report_type
    
    part_text = MIMEText(text_body, "plain", "utf-8")
    part_html = MIMEText(html_body, "html", "utf-8")
    msg.attach(part_text)
    msg.attach(part_html)
    
    if attachments:
        for att_name, att_bytes in attachments.items():
            part_att = MIMEApplication(att_bytes, Name=att_name)
            part_att['Content-Disposition'] = f'attachment; filename="{att_name}"'
            msg.attach(part_att)
            
    # 4. Dry Run Mode
    if dry_run or not smtp_host or not smtp_pass_clean:
        delivery_status = "DRY_RUN_SUCCESS" if dry_run else ("NOT_CONFIGURED" if not smtp_host or not smtp_pass_clean else "SUCCESS")
        masked = [mask_recipient(r) for r in recipients]
        res = {
            "event_id": event_id,
            "report_type": report_type,
            "delivery_status": delivery_status,
            "recipients_masked": masked,
            "message_hash": msg_hash,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "attempts": 0,
            "provider": "LOCAL_MOCK_DRYRUN" if dry_run else "UNCONFIGURED_SMTP"
        }
        ledger = load_ledger()
        ledger[f"{event_id}::{report_type}"] = res
        save_ledger(ledger)
        return res
        
    # 5. Live Transmission with Exponential Backoff Retry (Max 3 attempts)
    max_retries = 3
    attempt = 0
    last_error = None
    
    while attempt < max_retries:
        attempt += 1
        try:
            with smtplib.SMTP(smtp_host, smtp_port, timeout=15) as server:
                if use_tls:
                    server.starttls()
                if smtp_user and smtp_pass_clean:
                    server.login(smtp_user, smtp_pass_clean)
                server.send_message(msg)
            
            res = {
                "event_id": event_id,
                "report_type": report_type,
                "delivery_status": "SUCCESS",
                "recipients_masked": [mask_recipient(r) for r in recipients],
                "message_hash": msg_hash,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "attempts": attempt,
                "provider": smtp_host
            }
            ledger = load_ledger()
            ledger[f"{event_id}::{report_type}"] = res
            save_ledger(ledger)
            return res
        except Exception as e:
            last_error = str(e)
            time.sleep(2 ** (attempt - 1))
            
    res = {
        "event_id": event_id,
        "report_type": report_type,
        "delivery_status": "DELIVERY_FAILED",
        "error": last_error,
        "attempts": attempt,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    ledger = load_ledger()
    ledger[f"{event_id}::{report_type}"] = res
    save_ledger(ledger)
    return res
