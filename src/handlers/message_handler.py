from src.models.whatsapp_message import WhatsAppMessage
from src.outlook.service import OutlookService
from src.services.conversation_manager import ConversationManager
from src.services.ticket_manager import TicketManager
from src.utils.logger import logger_service
from src.whatsapp.utils import format_reply_for_email

log = logger_service.get_logger(__name__)


class MessageHandler:
    def __init__(
        self,
        outlook_service: OutlookService,
        conversation_manager: ConversationManager,
    ):
        self._outlook = outlook_service
        self._conversation = conversation_manager

    def handle(self, message: WhatsAppMessage):
        try:
            if not message.ticket_code:
                log.debug(f"Ignoring message without ticket code from {message.chat_id}")
                return

            log.info(f"Processing reply for ticket {message.ticket_code}")

            self._conversation.process_whatsapp_reply(message)

            email = self._conversation.get_email_by_ticket_code(message.ticket_code)
            if not email:
                log.warning(f"Email not found for ticket {message.ticket_code}")
                return

            item = self._outlook.get_item(email.entry_id)
            if not item:
                log.error(f"Could not open Outlook item for entry_id: {email.entry_id}")
                return

            reply_body = format_reply_for_email(
                original_subject=email.subject or "",
                reply_body=message.body,
                sender_name=message.sender_name or "Unknown",
            )

            # Remove ticket code from reply body
            clean_body = reply_body.replace(f"[{message.ticket_code}]", "").strip()

            success = self._outlook.reply_to_email(item, clean_body)
            if success:
                log.info(f"Reply sent for ticket {message.ticket_code}")
            else:
                log.error(f"Failed to send reply for ticket {message.ticket_code}")

        except Exception as e:
            log.error(f"Error handling WhatsApp message: {e}")
