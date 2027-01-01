# -*- coding: utf-8 -*-
"""
PIMES V9.5-R — Official Notification Dispatcher (Downstream Layer)
Dual-Channel Dispatcher:
- Telegram: Compact Operational Alert (FORMAL WARNING, WATCH, HISTORICAL)
- Email: Extended Scientific Report (FORMAL WARNING ONLY)
Strict Failure Isolation & Idempotency.
Zero scientific recalculation.
"""
import os, sys, json, hashlib, urllib.parse, urllib.request, smtplib
from datetime import datetime, timezone

# Ensure runtime modules are accessible
sys.path.insert(0, "/opt/pimes/laws/runtime")
try:
    import email_renderer
    import email_delivery
except ImportError:
    pass

def dispatch_event_notification(ctx, all_events_summary=None, attachments=None):
    """
    Main entry point for downstream event notification.
    Consumes immutable StructuredEventContext.
    """
    results = {
        "event_id": ctx.get("bmkg_event_id"),
        "telegram_dispatched": False,
        "email_dispatched": False,
        "email_policy_action": "NONE",
        "email_status": "SKIPPED",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    
    is_hist = ctx.get("is_historical", False)
    sys_state = ctx.get("system_state", "")
    is_formal_warning = ("WARNING" in sys_state or ctx.get("operational_decision") == "FORMAL WARNING") and not is_hist
    is_watch = "WATCH" in sys_state
    
    # 1. Dispatch Telegram (Always active for operational events)
    try:
        from execute_email_pipeline import render_telegram_message
        tg_text = render_telegram_message(ctx)
        bot_token = os.getenv("PIMES_TELEGRAM_BOT_TOKEN", "").strip()
        channel_id = os.getenv("PIMES_TELEGRAM_CHANNEL_ID", "@gprecursor").strip()
        if bot_token and channel_id:
            api_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
            payload = {"chat_id": channel_id, "text": tg_text, "parse_mode": "HTML"}
            data = urllib.parse.urlencode(payload).encode("utf-8")
            req = urllib.request.Request(api_url, data=data, method="POST")
            with urllib.request.urlopen(req, timeout=15) as resp:
                results["telegram_dispatched"] = (resp.status == 200)
    except Exception as e:
        results["telegram_error"] = str(e)
        print(f"[WARNING] Telegram dispatch error (isolated): {e}")

    # 2. Evaluate Email Policy (FORMAL WARNING ONLY)
    send_watch = os.getenv("PIMES_EMAIL_SEND_WATCH", "false").lower() == "true"
    send_hist = os.getenv("PIMES_EMAIL_SEND_HISTORICAL", "false").lower() == "true"
    dry_run = os.getenv("PIMES_EMAIL_DRY_RUN", "false").lower() == "true"
    
    if is_formal_warning:
        results["email_policy_action"] = "SEND_FORMAL_WARNING"
        try:
            import email_renderer, email_delivery
            html_b, subj = email_renderer.render_email_html(ctx, all_events_summary or [ctx])
            txt_b = email_renderer.render_email_plaintext(ctx, all_events_summary or [ctx])
            delivery_res = email_delivery.send_event_email(ctx, html_b, txt_b, subj, attachments=attachments, dry_run=dry_run)
            results["email_dispatched"] = (delivery_res.get("delivery_status") in ["SUCCESS", "DRY_RUN_SUCCESS"])
            results["email_status"] = delivery_res.get("delivery_status")
            results["email_details"] = delivery_res
        except Exception as e:
            results["email_status"] = f"DELIVERY_FAILED ({e})"
            print(f"[WARNING] Email delivery failure (isolated, inference unaffected): {e}")
    elif is_watch:
        results["email_policy_action"] = "SKIP_WATCH_DISABLED" if not send_watch else "SEND_WATCH"
        results["email_status"] = "SKIPPED_POLICY_WATCH_DISABLED"
    elif is_hist:
        results["email_policy_action"] = "SKIP_HISTORICAL_DISABLED" if not send_hist else "SEND_HISTORICAL"
        results["email_status"] = "SKIPPED_POLICY_HISTORICAL_DISABLED"
    else:
        results["email_policy_action"] = "SKIP_DEFAULT"
        results["email_status"] = "SKIPPED_POLICY_DEFAULT"
        
    return results
