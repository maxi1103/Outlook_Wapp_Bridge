from typing import List, Optional

from src.database.models import Email
from src.repositories.base import BaseRepository
from src.utils.logger import logger_service

log = logger_service.get_logger(__name__)


class EmailRepository(BaseRepository[Email]):
    def __init__(self, session=None):
        super().__init__(Email, session)

    def get_by_entry_id(self, entry_id: str) -> Optional[Email]:
        return self._session.query(Email).filter_by(entry_id=entry_id).first()

    def get_unprocessed(self) -> List[Email]:
        return self._session.query(Email).filter_by(processed=False).all()

    def get_by_sender_email(self, email: str, limit: int = 50) -> List[Email]:
        return (
            self._session.query(Email)
            .filter_by(sender_email=email)
            .order_by(Email.received_at.desc())
            .limit(limit)
            .all()
        )

    def exists_entry_id(self, entry_id: str) -> bool:
        return (
            self._session.query(Email.id)
            .filter_by(entry_id=entry_id)
            .first()
            is not None
        )

    def mark_processed(self, email_id: str):
        self.update(email_id, {"processed": True})
