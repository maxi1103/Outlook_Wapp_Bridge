import json
import time
from datetime import datetime, timezone
from typing import Callable, Optional

import requests

from src.config.settings import ConfigManager
from src.models.whatsapp_message import WhatsAppMessage
from src.whatsapp.service import WhatsAppProvider
from src.whatsapp.utils import extract_ticket_code
from src.utils.logger import logger_service

log = logger_service.get_logger(__name__)


class WhatsAppBusinessProvider(WhatsAppProvider):
    def __init__(self):
        self._config = ConfigManager()
        self._connected = False
        self._message_callback: Optional[Callable] = None
        self._webhook_secret = self._config.get("whatsapp.business_api.webhook_secret", "")

    @property
    def _api_url(self) -> str:
        base = self._config.get("whatsapp.business_api.api_url", "")
        phone_id = self._config.get("whatsapp.business_api.phone_number_id", "")
        return f"{base}/{phone_id}/messages"

    @property
    def _headers(self) -> dict:
        token = self._config.get("whatsapp.business_api.api_token", "")
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

    def connect(self) -> bool:
        if not self._config.get("whatsapp.business_api.api_token"):
            log.error("WhatsApp Business API token not configured")
            return False
        self._connected = True
        log.info("WhatsApp Business API configured")
        return True

    def disconnect(self):
        self._connected = False
        log.info("WhatsApp Business API disconnected")

    def is_connected(self) -> bool:
        return self._connected

    def send_message(self, chat_id: str, message: str) -> bool:
        try:
            payload = {
                "messaging_product": "whatsapp",
                "recipient_type": "individual",
                "to": chat_id,
                "type": "text",
                "text": {"body": message},
            }

            response = requests.post(
                self._api_url,
                headers=self._headers,
                json=payload,
                timeout=30,
            )
            response.raise_for_status()
            log.info(f"Message sent to {chat_id} via Business API")
            return True

        except requests.exceptions.RequestException as e:
            log.error(f"Failed to send Business API message: {e}")
            return False

    def on_message(self, callback: Callable[[WhatsAppMessage], None]):
        self._message_callback = callback

    def process_webhook(self, data: dict):
        try:
            if not self._message_callback:
                return

            entries = data.get("entry", [])
            for entry in entries:
                changes = entry.get("changes", [])
                for change in changes:
                    value = change.get("value", {})
                    messages = value.get("messages", [])

                    for msg in messages:
                        if msg.get("type") == "text":
                            from_number = msg.get("from", "")
                            text_body = msg.get("text", {}).get("body", "")

                            whatsapp_msg = WhatsAppMessage(
                                id=msg.get("id", ""),
                                chat_id=from_number,
                                sender_name=from_number,
                                sender_phone=from_number,
                                body=text_body,
                                timestamp=datetime.now(timezone.utc),
                                is_from_me=False,
                                has_ticket=extract_ticket_code(text_body) is not None,
                                ticket_code=extract_ticket_code(text_body),
                            )

                            self._message_callback(whatsapp_msg)

        except Exception as e:
            log.error(f"Error processing webhook: {e}")

    def get_chat_name(self, chat_id: str) -> Optional[str]:
        return chat_id

    def reconnect(self) -> bool:
        return self.connect()

    def verify_webhook(self, mode: str, token: str, challenge: str) -> Optional[str]:
        if mode == "subscribe" and token == self._webhook_secret:
            log.info("Webhook verified successfully")
            return challenge
        log.warning("Webhook verification failed")
        return None
