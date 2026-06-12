from datetime import datetime, timezone
from typing import List, Optional

from src.database.models import Ticket
from src.repositories.base import BaseRepository
from src.utils.logger import logger_service

log = logger_service.get_logger(__name__)


class TicketRepository(BaseRepository[Ticket]):
    def __init__(self, session=None):
        super().__init__(Ticket, session)

    def get_by_code(self, code: str) -> Optional[Ticket]:
        return self._session.query(Ticket).filter_by(code=code).first()

    def get_active(self) -> List[Ticket]:
        return (
            self._session.query(Ticket)
            .filter(Ticket.status.in_(["open", "replied"]))
            .all()
        )

    def get_by_status(self, status: str) -> List[Ticket]:
        return self._session.query(Ticket).filter_by(status=status).all()

    def get_by_whatsapp_chat(self, chat_id: str) -> Optional[Ticket]:
        return (
            self._session.query(Ticket)
            .filter_by(whatsapp_chat_id=chat_id)
            .filter(Ticket.status.in_(["open", "replied"]))
            .first()
        )

    def close_ticket(self, ticket_id: str):
        self.update(ticket_id, {
            "status": "closed",
            "closed_at": datetime.now(timezone.utc),
        })

    def get_next_code_number(self, prefix: str = "TKT") -> int:
        import re
        pattern = f"{prefix}-"
        tickets = (
            self._session.query(Ticket)
            .filter(Ticket.code.like(f"{pattern}%"))
            .all()
        )
        max_num = 0
        for t in tickets:
            match = re.search(rf"{pattern}(\d+)", t.code)
            if match:
                num = int(match.group(1))
                if num > max_num:
                    max_num = num
        return max_num + 1
