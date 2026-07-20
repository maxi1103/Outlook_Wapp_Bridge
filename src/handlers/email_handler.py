from src.models.email_data import EmailData
from src.outlook.service import OutlookService
from src.services.conversation_manager import ConversationManager
from src.telegram.service import TelegramBotService
from src.telegram.utils import format_email_for_telegram
from src.utils.logger import logger_service

log = logger_service.get_logger(__name__)


class EmailHandler:
    def __init__(
        self,
        telegram_service: TelegramBotService,
        conversation_manager: ConversationManager,
        outlook_service: OutlookService,
        target_chat_id: int,
    ):
        self._telegram = telegram_service
        self._conversation = conversation_manager
        self._outlook = outlook_service
        self._target_chat_id = target_chat_id

    def handle(self, email_data: EmailData):
        try:
            log.info(f"Handling email: {email_data.subject}")

            ticket_code = self._conversation.process_incoming_email(
                email_data, str(self._target_chat_id)
            )

            if not ticket_code:
                log.warning(f"Email already processed, skipping: {email_data.subject}")
                return

            attachment_info = ""
            if email_data.attachments:
                names = [a.filename for a in email_data.attachments]
                attachment_info = f"\U0001f4ce Adjuntos: {', '.join(names)}"

            message = format_email_for_telegram(
                ticket_code=ticket_code,
                sender_name=email_data.sender_name or "Unknown",
                sender_email=email_data.sender_email,
                subject=email_data.subject or "(No subject)",
                body=email_data.body or "",
                attachment_info=attachment_info,
            )

            sent = self._telegram.send_message(self._target_chat_id, message)
            if sent:
                log.info(f"Email sent to Telegram: ticket={ticket_code}")
            else:
                log.error(f"Failed to send email to Telegram: ticket={ticket_code}")

        except Exception as e:
            log.error(f"Error handling email: {e}")
