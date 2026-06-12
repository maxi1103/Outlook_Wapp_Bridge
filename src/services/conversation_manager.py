from datetime import datetime, timezone
from typing import List, Optional

from src.database.connection import db_manager
from src.database.models import (
    Attachment as AttachmentModel,
    Conversation as ConversationModel,
    Email as EmailModel,
    Message as MessageModel,
)
from src.models.email_data import EmailData
from src.models.whatsapp_message import WhatsAppMessage
from src.repositories.attachment_repository import AttachmentRepository
from src.repositories.conversation_repository import ConversationRepository
from src.repositories.email_repository import EmailRepository
from src.repositories.message_repository import MessageRepository
from src.repositories.ticket_repository import TicketRepository
from src.services.ticket_manager import TicketManager
from src.utils.logger import logger_service

log = logger_service.get_logger(__name__)


class ConversationManager:
    def __init__(self):
        self._email_repo = EmailRepository()
        self._ticket_repo = TicketRepository()
        self._message_repo = MessageRepository()
        self._conversation_repo = ConversationRepository()
        self._attachment_repo = AttachmentRepository()
        self._ticket_manager = TicketManager()

    def process_incoming_email(self, email_data: EmailData, whatsapp_chat_id: str) -> Optional[str]:
        try:
            if self._email_repo.exists_entry_id(email_data.entry_id):
                log.debug(f"Email already processed: {email_data.entry_id}")
                return None

            email_model = EmailModel(
                entry_id=email_data.entry_id,
                conversation_id=email_data.conversation_id,
                sender_name=email_data.sender_name,
                sender_email=email_data.sender_email,
                subject=email_data.subject,
                body=email_data.body,
                received_at=email_data.received_at,
            )
            saved_email = self._email_repo.save(email_model)

            for att_data in email_data.attachments:
                attachment = AttachmentModel(
                    email_id=saved_email.id,
                    filename=att_data.filename,
                    size=att_data.size,
                    mime_type=att_data.mime_type,
                )
                self._attachment_repo.save(attachment)

            ticket = self._ticket_manager.create_ticket(
                email_id=saved_email.id,
                whatsapp_chat_id=whatsapp_chat_id,
            )

            message = MessageModel(
                ticket_id=ticket.id,
                direction="outgoing",
                source="outlook",
                content=email_data.subject or "(No subject)",
            )
            self._message_repo.save(message)

            conversation = ConversationModel(
                ticket_id=ticket.id,
                email_entry_id=email_data.entry_id,
            )
            self._conversation_repo.save(conversation)

            log.info(f"Email processed: ticket={ticket.code}, from={email_data.sender_email}")
            return ticket.code

        except Exception as e:
            log.error(f"Error processing incoming email: {e}")
            return None

    def process_whatsapp_reply(self, message: WhatsAppMessage) -> bool:
        try:
            ticket_code = message.ticket_code
            if not ticket_code:
                log.warning(f"Message without ticket code from {message.chat_id}")
                return False

            ticket = self._ticket_manager.get_ticket_by_code(ticket_code)
            if not ticket:
                log.warning(f"Ticket not found: {ticket_code}")
                return False

            message_model = MessageModel(
                ticket_id=ticket.id,
                direction="incoming",
                source="whatsapp",
                content=message.body,
            )
            self._message_repo.save(message_model)

            self._conversation_repo.update_by_ticket(
                ticket.id, {"last_activity": datetime.now(timezone.utc)}
            )

            log.info(f"WhatsApp reply stored for ticket {ticket_code}")
            return True

        except Exception as e:
            log.error(f"Error processing WhatsApp reply: {e}")
            return False

    def get_email_by_ticket_code(self, ticket_code: str) -> Optional[EmailModel]:
        ticket = self._ticket_manager.get_ticket_by_code(ticket_code)
        if not ticket:
            return None
        return self._email_repo.get_by_id(ticket.email_id)

    def get_ticket_history(self, ticket_code: str) -> List[MessageModel]:
        ticket = self._ticket_manager.get_ticket_by_code(ticket_code)
        if not ticket:
            return []
        return self._message_repo.get_by_ticket_id(ticket.id)

    def get_conversation_by_entry_id(self, entry_id: str) -> Optional[ConversationModel]:
        return self._conversation_repo.get_by_entry_id(entry_id)

    def get_recent_conversations(self, limit: int = 20) -> list:
        return (
            db_manager.get_session()
            .query(ConversationModel)
            .order_by(ConversationModel.last_activity.desc())
            .limit(limit)
            .all()
        )

    def refresh_repositories(self):
        session = db_manager.get_session()
        self._email_repo = EmailRepository(session)
        self._ticket_repo = TicketRepository(session)
        self._message_repo = MessageRepository(session)
        self._conversation_repo = ConversationRepository(session)
        self._attachment_repo = AttachmentRepository(session)
        self._ticket_manager._repository = self._ticket_repo
