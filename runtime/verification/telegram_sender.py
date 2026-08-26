import os
import json
import requests

# Telegram Bot configuration – replace with environment variables for production
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN', '8761662838:AAFLFzFQ5pGYlwCRGEKNw-D5VL4dfij0zYE')
# The bot can send to a channel by its username (prefixed with @) or a chat ID.
# Using the provided channel link, we derive the username "gprecursor".
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID', '@gprecursor')


def send_telegram_message(text: str) -> None:
    """Send a markdown‑formatted message to the configured Telegram chat.

    The function logs a warning on failure but never raises, so the daily‑report
    generation continues even if Telegram is unreachable.
    """
    if not TELEGRAM_BOT_TOKEN:
        print('[WARNING] Telegram bot token not set – skipping notification')
        return

    api_url = f'https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage'
    payload = {
        'chat_id': TELEGRAM_CHAT_ID,
        'text': text,
        'parse_mode': 'Markdown',
        'disable_web_page_preview': True,
    }
    try:
        response = requests.post(api_url, json=payload, timeout=10)
        if response.status_code != 200:
            print(f"[WARNING] Telegram notification failed: {response.status_code} {response.text}")
        else:
            resp_json = response.json()
            if not resp_json.get('ok'):
                print(f"[WARNING] Telegram API error: {resp_json}")
    except Exception as e:
        print(f"[WARNING] Exception while sending Telegram message: {e}")
