from src.models.email_data import EmailData
from src.outlook.service import OutlookService
from src.services.conversation_manager import ConversationManager
from src.services.ticket_manager import TicketManager
from src.utils.logger import logger_service
from src.whatsapp.service import WhatsAppService
from src.whatsapp.utils import format_email_for_whatsapp

log = logger_service.get_logger(__name__)


class EmailHandler:
    def __init__(
        self,
        whatsapp_service: WhatsAppService,
        conversation_manager: ConversationManager,
        outlook_service: OutlookService,
        target_chat_id: str,
    ):
        self._whatsapp = whatsapp_service
        self._conversation = conversation_manager
        self._outlook = outlook_service
        self._target_chat_id = target_chat_id

    def handle(self, email_data: EmailData):
        try:
            log.info(f"Handling email: {email_data.subject}")

            ticket_code = self._conversation.process_incoming_email(
                email_data, self._target_chat_id
            )

            if not ticket_code:
                log.warning(f"Email already processed, skipping: {email_data.subject}")
                return

            attachment_info = ""
            if email_data.attachments:
                names = [a.filename for a in email_data.attachments]
                attachment_info = f"📎 Adjuntos: {', '.join(names)}"

            message = format_email_for_whatsapp(
                ticket_code=ticket_code,
                sender_name=email_data.sender_name or "Unknown",
                sender_email=email_data.sender_email,
                subject=email_data.subject or "(No subject)",
                body=email_data.body or "",
                attachment_info=attachment_info,
            )

            sent = self._whatsapp.send_message(self._target_chat_id, message)
            if sent:
                log.info(f"Email sent to WhatsApp: ticket={ticket_code}")
            else:
                log.error(f"Failed to send email to WhatsApp: ticket={ticket_code}")

        except Exception as e:
            log.error(f"Error handling email: {e}")
