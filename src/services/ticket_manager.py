from datetime import datetime, timezone
from typing import Optional

from src.config.settings import ConfigManager
from src.database.connection import db_manager
from src.database.models import Ticket
from src.repositories.ticket_repository import TicketRepository
from src.utils.logger import logger_service

log = logger_service.get_logger(__name__)


class TicketManager:
    def __init__(self):
        self._config = ConfigManager()
        self._repository = TicketRepository()

    def create_ticket(self, email_id: str, whatsapp_chat_id: Optional[str] = None) -> Ticket:
        prefix = self._config.get("tickets.prefix", "TKT")
        next_num = self._repository.get_next_code_number(prefix)
        code = f"{prefix}-{next_num:04d}"

        ticket = Ticket(
            code=code,
            email_id=email_id,
            status="open",
            whatsapp_chat_id=whatsapp_chat_id,
        )

        created = self._repository.save(ticket)
        log.info(f"Ticket created: {code} for email {email_id}")
        return created

    def get_ticket(self, ticket_id: str) -> Optional[Ticket]:
        return self._repository.get_by_id(ticket_id)

    def get_ticket_by_code(self, code: str) -> Optional[Ticket]:
        return self._repository.get_by_code(code)

    def get_ticket_by_whatsapp_chat(self, chat_id: str) -> Optional[Ticket]:
        return self._repository.get_by_whatsapp_chat(chat_id)

    def close_ticket(self, ticket_id: str):
        self._repository.close_ticket(ticket_id)
        log.info(f"Ticket closed: {ticket_id}")

    def mark_replied(self, ticket_id: str):
        self._repository.update(ticket_id, {"status": "replied"})
        log.info(f"Ticket marked as replied: {ticket_id}")

    def get_active_tickets(self) -> list:
        return self._repository.get_active()

    def refresh_session(self):
        self._repository = TicketRepository()
