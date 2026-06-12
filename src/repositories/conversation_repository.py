from typing import List, Optional

from src.database.models import Conversation
from src.repositories.base import BaseRepository
from src.utils.logger import logger_service

log = logger_service.get_logger(__name__)


class ConversationRepository(BaseRepository[Conversation]):
    def __init__(self, session=None):
        super().__init__(Conversation, session)

    def get_by_ticket_id(self, ticket_id: str) -> List[Conversation]:
        return (
            self._session.query(Conversation)
            .filter_by(ticket_id=ticket_id)
            .all()
        )

    def get_active(self) -> List[Conversation]:
        return (
            self._session.query(Conversation)
            .filter_by(status="active")
            .all()
        )

    def get_by_entry_id(self, entry_id: str) -> Optional[Conversation]:
        return (
            self._session.query(Conversation)
            .filter_by(email_entry_id=entry_id)
            .first()
        )

    def update_by_ticket(self, ticket_id: str, data: dict):
        conversations = self.get_by_ticket_id(ticket_id)
        for conv in conversations:
            for key, value in data.items():
                setattr(conv, key, value)
        self._session.commit()

    def archive(self, conversation_id: str):
        self.update(conversation_id, {"status": "archived"})
