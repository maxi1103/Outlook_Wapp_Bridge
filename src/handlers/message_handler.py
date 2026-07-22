from src.models.telegram_message import TelegramMessage
from src.outlook.service import OutlookService
from src.services.conversation_manager import ConversationManager
from src.telegram.utils import format_reply_for_email
from src.utils.logger import logger_service

log = logger_service.get_logger(__name__)


class MessageHandler:
    def __init__(
        self,
        outlook_service: OutlookService,
        conversation_manager: ConversationManager,
    ):
        self._outlook = outlook_service
        self._conversation = conversation_manager

    def handle(self, message: TelegramMessage):
        try:
            if not message.ticket_code:
                log.debug(f"Ignoring message without ticket code from {message.chat_id}")
                return

            log.info(f"Processing reply for ticket {message.ticket_code}")

            self._conversation.process_incoming_reply(message)

            email = self._conversation.get_email_by_ticket_code(message.ticket_code)
            if not email:
                log.warning(f"Email not found for ticket {message.ticket_code}")
                return

            item = self._outlook.get_item(email.entry_id)
            if not item:
                log.error(
                    f"Could not find Outlook item for ticket {message.ticket_code} "
                    f"(entry_id={email.entry_id}). The email may have been moved or deleted."
                )
                return

            reply_body = format_reply_for_email(
                original_subject=email.subject or "",
                reply_body=message.text,
                sender_name=message.sender_name or "Unknown",
            )

            clean_body = reply_body.replace(f"[{message.ticket_code}]", "").strip()

            success = self._outlook.reply_to_email(item, clean_body)
            if success:
                log.info(f"Reply sent for ticket {message.ticket_code}")
            else:
                log.error(f"Failed to send reply for ticket {message.ticket_code}")

        except Exception as e:
            log.error(f"Error handling Telegram message: {e}")
