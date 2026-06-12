from typing import List, Optional

from src.database.models import Message
from src.repositories.base import BaseRepository
from src.utils.logger import logger_service

log = logger_service.get_logger(__name__)


class MessageRepository(BaseRepository[Message]):
    def __init__(self, session=None):
        super().__init__(Message, session)

    def get_by_ticket_id(self, ticket_id: str) -> List[Message]:
        return (
            self._session.query(Message)
            .filter_by(ticket_id=ticket_id)
            .order_by(Message.sent_at.asc())
            .all()
        )

    def get_by_direction(self, direction: str, limit: int = 100) -> List[Message]:
        return (
            self._session.query(Message)
            .filter_by(direction=direction)
            .order_by(Message.sent_at.desc())
            .limit(limit)
            .all()
        )

    def get_recent_by_ticket(self, ticket_id: str, limit: int = 10) -> List[Message]:
        return (
            self._session.query(Message)
            .filter_by(ticket_id=ticket_id)
            .order_by(Message.sent_at.desc())
            .limit(limit)
            .all()
        )
