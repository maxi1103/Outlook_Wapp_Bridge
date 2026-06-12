import time
import threading
from typing import Callable, List, Optional

from src.config.settings import ConfigManager
from src.models.email_data import EmailData
from src.outlook.service import OutlookService
from src.outlook.utils import extract_email_data
from src.utils.logger import logger_service

log = logger_service.get_logger(__name__)


class OutlookMonitor:
    def __init__(self):
        self._config = ConfigManager()
        self._service = OutlookService()
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._on_email_received: List[Callable[[EmailData], None]] = []
        self._last_check_entry_ids: set = set()
        self._lock = threading.Lock()

    @property
    def service(self) -> OutlookService:
        return self._service

    def on_email_received(self, callback: Callable[[EmailData], None]):
        self._on_email_received.append(callback)

    def remove_callback(self, callback: Callable):
        if callback in self._on_email_received:
            self._on_email_received.remove(callback)

    def start_monitoring(self):
        if self._running:
            log.warning("Monitor is already running")
            return

        self._running = True
        self._thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._thread.start()
        log.info("Outlook monitor started")

    def stop_monitoring(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        log.info("Outlook monitor stopped")

    def _monitor_loop(self):
        while self._running:
            try:
                if not self._service.is_connected():
                    log.warning("Outlook disconnected, attempting reconnect...")
                    self._auto_reconnect()
                    continue

                self._check_new_emails()

            except Exception as e:
                log.error(f"Monitor error: {e}")
                self._handle_connection_error()

            interval = self._config.get("outlook.poll_interval_seconds", 10)
            time.sleep(interval)

    def _check_new_emails(self):
        try:
            emails = self._service.get_unread_emails()
            new_emails = []

            with self._lock:
                for email in emails:
                    if email.entry_id not in self._last_check_entry_ids:
                        self._last_check_entry_ids.add(email.entry_id)
                        new_emails.append(email)

                if len(self._last_check_entry_ids) > 10000:
                    self._last_check_entry_ids = set(list(self._last_check_entry_ids)[-5000:])

            for email in new_emails:
                log.info(f"New email detected: {email.subject} from {email.sender_email}")
                if self._config.get("outlook.mark_as_read", True):
                    try:
                        if email.raw_item:
                            self._service.mark_as_read(email.raw_item)
                    except Exception as e:
                        log.warning(f"Failed to mark email as read: {e}")

                for callback in self._on_email_received:
                    try:
                        callback(email)
                    except Exception as e:
                        log.error(f"Callback error: {e}")

        except Exception as e:
            log.error(f"Error checking new emails: {e}")

    def _auto_reconnect(self):
        max_attempts = self._config.get("outlook.max_reconnect_attempts", 5)
        delay = self._config.get("outlook.reconnect_delay_seconds", 5)

        for attempt in range(1, max_attempts + 1):
            log.info(f"Reconnect attempt {attempt}/{max_attempts}")
            try:
                self._service.reconnect()
                log.info("Outlook reconnected successfully")
                return True
            except Exception as e:
                log.error(f"Reconnect attempt {attempt} failed: {e}")
                if attempt < max_attempts:
                    time.sleep(delay * attempt)

        log.critical("All reconnect attempts failed")
        return False

    def _handle_connection_error(self):
        if self._config.get("outlook.auto_reconnect", True):
            self._auto_reconnect()
