import asyncio
import json
import os
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

from src.config.settings import ConfigManager
from src.models.whatsapp_message import WhatsAppMessage
from src.whatsapp.service import WhatsAppProvider
from src.whatsapp.utils import extract_ticket_code
from src.utils.logger import logger_service

log = logger_service.get_logger(__name__)


class WhatsAppWebProvider(WhatsAppProvider):
    def __init__(self):
        self._config = ConfigManager()
        self._page = None
        self._browser = None
        self._playwright = None
        self._connected = False
        self._message_callback: Optional[Callable] = None
        self._running = False
        self._listener_thread: Optional[threading.Thread] = None
        self._known_messages: set = set()

    def connect(self) -> bool:
        try:
            self._start_browser()
            self._connected = True
            log.info("WhatsApp Web connected")
            return True
        except Exception as e:
            log.error(f"Failed to connect WhatsApp Web: {e}")
            return False

    def _start_browser(self):
        from playwright.sync_api import sync_playwright

        self._playwright = sync_playwright().start()

        user_data_dir = self._config.get("whatsapp.web.user_data_dir", "data/whatsapp_profile")
        user_data_path = Path(user_data_dir)
        user_data_path.mkdir(parents=True, exist_ok=True)

        headless = self._config.get("whatsapp.web.headless", False)

        self._browser = self._playwright.chromium.launch_persistent_context(
            user_data_dir=str(user_data_path),
            headless=headless,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
            ],
        )

        self._page = self._browser.pages[0] if self._browser.pages else self._browser.new_page()
        self._page.goto("https://web.whatsapp.com", wait_until="domcontentloaded")

        if self._wait_for_login():
            log.info("WhatsApp Web authenticated")
            self._start_listener()
        else:
            raise TimeoutError("WhatsApp Web login timeout")

    def _wait_for_login(self) -> bool:
        timeout = self._config.get("whatsapp.web.qr_timeout_seconds", 120)
        log.info(f"Waiting for WhatsApp Web login (timeout: {timeout}s)...")

        try:
            self._page.wait_for_selector("[data-testid='chat-list']", timeout=timeout * 1000)
            return True
        except Exception:
            return False

    def _start_listener(self):
        self._running = True
        self._listener_thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._listener_thread.start()

    def _listen_loop(self):
        log.info("WhatsApp message listener started")
        last_messages = set()

        while self._running:
            try:
                current_messages = self._get_visible_messages()
                new_messages = current_messages - last_messages

                for msg_data in new_messages:
                    try:
                        whatsapp_msg = self._parse_message(msg_data)
                        if whatsapp_msg and not whatsapp_msg.is_from_me:
                            if whatsapp_msg.id not in self._known_messages:
                                self._known_messages.add(whatsapp_msg.id)
                                if self._message_callback:
                                    self._message_callback(whatsapp_msg)
                    except Exception as e:
                        log.debug(f"Error parsing message: {e}")

                last_messages = current_messages
                time.sleep(2)

            except Exception as e:
                log.error(f"Listener error: {e}")
                time.sleep(5)

    def _get_visible_messages(self) -> set:
        messages = set()
        try:
            elements = self._page.query_selector_all("[data-testid='conversation-panel-messages'] [data-testid='conversation-panel-wrapper'] div[role='row']")
            for elem in elements:
                try:
                    data = elem.get_attribute("data-id")
                    if data:
                        messages.add(data)
                except Exception:
                    pass
        except Exception:
            pass
        return messages

    def _parse_message(self, msg_id: str) -> Optional[WhatsAppMessage]:
        try:
            selector = f"[data-id='{msg_id}']"
            elem = self._page.query_selector(selector)
            if not elem:
                return None

            text_elem = elem.query_selector("[data-testid='conversation-panel-message-body']")
            body = text_elem.inner_text() if text_elem else ""

            is_from_me = elem.get_attribute("data-is-from-me") == "true" if elem else False

            chat_title = self._page.query_selector("[data-testid='conversation-info-header'] [data-testid='conversation-info-header-title']")
            chat_name = chat_title.inner_text() if chat_title else "Unknown"

            chat_id = chat_name

            timestamp_elem = elem.query_selector("[data-testid='message-timestamp']")
            ts = int(timestamp_elem.get_attribute("data-timestamp")) if timestamp_elem else int(time.time())

            whatsapp_msg = WhatsAppMessage(
                id=msg_id,
                chat_id=chat_id,
                sender_name=chat_name if not is_from_me else "Me",
                sender_phone=chat_id,
                body=body,
                timestamp=datetime.fromtimestamp(ts, tz=timezone.utc),
                is_from_me=is_from_me,
                has_ticket=extract_ticket_code(body) is not None,
                ticket_code=extract_ticket_code(body),
            )
            return whatsapp_msg
        except Exception as e:
            log.debug(f"Failed to parse message {msg_id}: {e}")
            return None

    def send_message(self, chat_id: str, message: str) -> bool:
        try:
            search_box = self._page.query_selector("[data-testid='chat-list-search']")
            if search_box:
                search_box.fill("")
                search_box.fill(chat_id)
                time.sleep(2)

                contact = self._page.query_selector(f"[data-testid='chat-list-item-{chat_id}']")
                if not contact:
                    contact = self._page.query_selector(f"text='{chat_id}'")
                if contact:
                    contact.click()
                    time.sleep(1)
                else:
                    log.warning(f"Chat {chat_id} not found, cannot send message")
                    return False

            message_box = self._page.query_selector("[data-testid='conversation-compose-box-input']")
            if not message_box:
                log.error("Message input box not found")
                return False

            message_box.fill(message)
            time.sleep(0.5)

            send_button = self._page.query_selector("[data-testid='compose-btn-send']")
            if send_button:
                send_button.click()
            else:
                message_box.press("Enter")

            log.info(f"Message sent to {chat_id}")
            return True

        except Exception as e:
            log.error(f"Failed to send message to {chat_id}: {e}")
            return False

    def on_message(self, callback: Callable):
        self._message_callback = callback

    def get_chat_name(self, chat_id: str) -> Optional[str]:
        return chat_id

    def is_connected(self) -> bool:
        return self._connected

    def disconnect(self):
        self._running = False
        self._connected = False
        try:
            if self._browser:
                self._browser.close()
            if self._playwright:
                self._playwright.stop()
        except Exception as e:
            log.warning(f"Error disconnecting WhatsApp: {e}")
        log.info("WhatsApp Web disconnected")

    def reconnect(self) -> bool:
        self.disconnect()
        time.sleep(3)
        return self.connect()
