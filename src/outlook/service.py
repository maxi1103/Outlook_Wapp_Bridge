from datetime import datetime, timezone
from typing import List, Optional

from src.config.settings import ConfigManager
from src.models.email_data import EmailData
from src.outlook.utils import extract_email_data, sanitize_email_body
from src.utils.logger import logger_service

log = logger_service.get_logger(__name__)


class OutlookService:
    def __init__(self):
        self._config = ConfigManager()
        self._app = None
        self._namespace = None
        self._mapi_namespace = None

    @property
    def application(self):
        if self._app is None:
            self._connect()
        return self._app

    def _connect(self):
        try:
            import win32com.client
            self._app = win32com.client.Dispatch("Outlook.Application")
            self._namespace = self._app.GetNamespace("MAPI")
            log.info("Connected to Outlook")
        except Exception as e:
            log.error(f"Failed to connect to Outlook: {e}")
            self._app = None
            raise

    def is_connected(self) -> bool:
        try:
            if self._app is None:
                return False
            _ = self._app.Name
            return True
        except Exception:
            return False

    def disconnect(self):
        self._app = None
        self._namespace = None
        log.info("Disconnected from Outlook")

    def reconnect(self):
        self.disconnect()
        self._connect()

    def get_inbox(self):
        try:
            return self._namespace.GetDefaultFolder(6)
        except Exception as e:
            log.error(f"Failed to get inbox: {e}")
            raise

    def get_folder(self, folder_name: str):
        inbox = self.get_inbox()
        for folder in inbox.Folders:
            if folder.Name.lower() == folder_name.lower():
                return folder
        log.warning(f"Folder '{folder_name}' not found, using INBOX")
        return inbox

    def get_item(self, entry_id: str):
        try:
            return self._namespace.GetItemFromID(entry_id)
        except Exception as e:
            log.warning(f"GetItemFromID failed for {entry_id}: {e}")
        try:
            default_store = self._namespace.DefaultStore
            store_id = default_store.StoreID
            return self._namespace.GetItemFromID(entry_id, store_id)
        except Exception as e:
            log.warning(f"GetItemFromID with StoreID failed for {entry_id}: {e}")
        return self._search_item_by_entry_id(entry_id)

    def _search_item_by_entry_id(self, entry_id: str):
        try:
            inbox = self.get_inbox()
            items = inbox.Items
            items.Sort("[ReceivedTime]", True)
            for item in items:
                try:
                    if getattr(item, "EntryID", None) == entry_id:
                        return item
                except Exception:
                    continue
            log.error(f"Item not found by search either: {entry_id}")
            return None
        except Exception as e:
            log.error(f"Search fallback failed for {entry_id}: {e}")
            return None

    def get_unread_emails(self) -> List[EmailData]:
        emails = []
        try:
            folder = self.get_inbox()
            items = folder.Items
            items.Sort("[ReceivedTime]", True)

            count = 0
            for item in items:
                if count >= 50:
                    break
                try:
                    if getattr(item, "UnRead", False) and getattr(item, "Class", None) == 43:
                        email_data = extract_email_data(item)
                        if email_data:
                            emails.append(email_data)
                            count += 1
                except Exception as e:
                    log.warning(f"Error processing item: {e}")
                    continue
        except Exception as e:
            log.error(f"Error fetching unread emails: {e}")
        return emails

    def get_recent_emails(self, minutes: int = 5) -> List[EmailData]:
        emails = []
        try:
            folder = self.get_inbox()
            items = folder.Items
            items.Sort("[ReceivedTime]", True)

            cutoff = datetime.now(timezone.utc).timestamp() - (minutes * 60)

            for item in items:
                try:
                    received = getattr(item, "ReceivedTime", None)
                    if received:
                        if hasattr(received, "timestamp"):
                            item_ts = received.timestamp()
                        else:
                            item_ts = received
                        if item_ts < cutoff:
                            break

                    if getattr(item, "Class", None) == 43:
                        email_data = extract_email_data(item)
                        if email_data:
                            emails.append(email_data)
                except Exception:
                    continue
        except Exception as e:
            log.error(f"Error fetching recent emails: {e}")
        return emails

    def reply_to_email(self, item, body: str) -> bool:
        try:
            reply = item.Reply()
            reply.Body = body
            reply.Send()
            log.info(f"Reply sent to email: {item.Subject}")
            return True
        except Exception as e:
            log.error(f"Failed to reply to email: {e}")
            return False

    def mark_as_read(self, item):
        try:
            item.UnRead = False
            item.Save()
        except Exception as e:
            log.warning(f"Failed to mark as read: {e}")

    def get_mailbox_info(self) -> dict:
        try:
            return {
                "name": self._namespace.CurrentUser.Name,
                "email": self._namespace.CurrentUser.Address,
            }
        except Exception as e:
            log.warning(f"Failed to get mailbox info: {e}")
            return {"name": "Unknown", "email": "unknown"}
