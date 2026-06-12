from typing import List, Optional

from src.database.models import Attachment
from src.repositories.base import BaseRepository
from src.utils.logger import logger_service

log = logger_service.get_logger(__name__)


class AttachmentRepository(BaseRepository[Attachment]):
    def __init__(self, session=None):
        super().__init__(Attachment, session)

    def get_by_email_id(self, email_id: str) -> List[Attachment]:
        return (
            self._session.query(Attachment)
            .filter_by(email_id=email_id)
            .all()
        )

    def get_by_filename(self, filename: str) -> List[Attachment]:
        return (
            self._session.query(Attachment)
            .filter_by(filename=filename)
            .all()
        )
