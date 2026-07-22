import re
from datetime import datetime, timezone
from typing import Optional

from src.models.email_data import AttachmentData, EmailData
from src.utils.logger import logger_service

log = logger_service.get_logger(__name__)


def _sanitize_str(value) -> Optional[str]:
    if value is None:
        return None
    s = str(value)
    return s.encode("utf-8", errors="replace").decode("utf-8")


def extract_email_data(item) -> Optional[EmailData]:
    try:
        attachments = []
        if hasattr(item, "Attachments") and item.Attachments:
            for att in item.Attachments:
                try:
                    attachment = AttachmentData(
                        filename=att.FileName,
                        size=getattr(att, "Size", None),
                        mime_type=getattr(att, "MIMEType", None),
                    )
                    attachments.append(attachment)
                except Exception as e:
                    log.warning(f"Failed to extract attachment: {e}")

        received_at = getattr(item, "ReceivedTime", None)
        if received_at and not isinstance(received_at, datetime):
            try:
                received_at = datetime.fromisoformat(str(received_at))
            except (ValueError, TypeError):
                received_at = datetime.now(timezone.utc)

        email_data = EmailData(
            entry_id=str(item.EntryID),
            conversation_id=_sanitize_str(getattr(item, "ConversationID", None)),
            sender_name=_sanitize_str(getattr(item, "SenderName", None)),
            sender_email=_extract_sender_email(item),
            subject=_sanitize_str(getattr(item, "Subject", None)),
            body=_sanitize_str(getattr(item, "Body", None)),
            received_at=received_at,
            attachments=attachments,
            raw_item=item,
        )
        return email_data
    except Exception as e:
        log.error(f"Failed to extract email data: {e}")
        return None


def _extract_sender_email(item) -> str:
    try:
        if hasattr(item, "Sender") and item.Sender:
            sender = item.Sender
            if hasattr(sender, "Address"):
                return sender.Address
            if hasattr(sender, "SMTPAddress"):
                return sender.SMTPAddress
        if hasattr(item, "SenderEmailAddress"):
            return item.SenderEmailAddress
        if hasattr(item, "ReceivedRepresentatives") and item.ReceivedRepresentatives:
            return item.ReceivedRepresentatives[0].Address
    except Exception:
        pass
    return "unknown@unknown.com"


def sanitize_email_body(body: str, max_length: int = 5000) -> str:
    if not body:
        return ""
    cleaned = re.sub(r"\s+", " ", body).strip()
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length] + "..."
    return cleaned
