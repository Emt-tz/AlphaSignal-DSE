import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import os
import json
import requests
import logging

log = logging.getLogger("alphasignal.telegram")

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHANNEL_ID = os.getenv("TELEGRAM_CHANNEL_ID", "")


class TelegramNotifier:
    def __init__(self, bot_token: str = None, channel_id: str = None):
        self.bot_token = bot_token or TELEGRAM_BOT_TOKEN
        self.channel_id = channel_id or TELEGRAM_CHANNEL_ID
        self.api_base = f"https://api.telegram.org/bot{self.bot_token}"

    @property
    def is_configured(self) -> bool:
        return bool(self.bot_token and self.channel_id)

    def send_message(self, text: str, parse_mode: str = "Markdown") -> bool:
        if not self.is_configured:
            log.warning("Telegram not configured — set TELEGRAM_BOT_TOKEN and TELEGRAM_CHANNEL_ID")
            return False

        payload = {
            "chat_id": self.channel_id,
            "text": text,
            "parse_mode": parse_mode,
            "disable_web_page_preview": True,
        }

        try:
            resp = requests.post(f"{self.api_base}/sendMessage", json=payload, timeout=10)
            resp.raise_for_status()
            log.info("Telegram message sent successfully")
            return True
        except requests.RequestException as e:
            log.error(f"Telegram send failed: {e}")
            return False

    def send_daily_report(self, report: dict) -> bool:
        from src.pipeline.daily_runner import format_telegram_message
        message = format_telegram_message(report)
        return self.send_message(message)


class WhatsAppNotifier:
    def __init__(self):
        self.api_token = os.getenv("WHATSAPP_API_TOKEN", "")
        self.phone_number_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")

    @property
    def is_configured(self) -> bool:
        return bool(self.api_token and self.phone_number_id)

    def send_message(self, to: str, text: str) -> bool:
        if not self.is_configured:
            log.warning("WhatsApp not configured")
            return False

        url = f"https://graph.facebook.com/v18.0/{self.phone_number_id}/messages"
        headers = {"Authorization": f"Bearer {self.api_token}"}
        payload = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "text",
            "text": {"body": text},
        }

        try:
            resp = requests.post(url, json=payload, headers=headers, timeout=10)
            resp.raise_for_status()
            return True
        except requests.RequestException as e:
            log.error(f"WhatsApp send failed: {e}")
            return False
