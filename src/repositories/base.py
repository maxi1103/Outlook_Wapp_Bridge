from typing import Any, Dict, Generic, List, Optional, Type, TypeVar

from sqlalchemy.orm import Session

from src.database.connection import db_manager
from src.utils.logger import logger_service

T = TypeVar("T")
log = logger_service.get_logger(__name__)


class BaseRepository(Generic[T]):
    def __init__(self, model_class: Type[T], session: Optional[Session] = None):
        self._model_class = model_class
        self._session = session or db_manager.get_session()

    @property
    def session(self) -> Session:
        return self._session

    def save(self, instance: T) -> T:
        try:
            self._session.add(instance)
            self._session.commit()
            self._session.refresh(instance)
            return instance
        except Exception as e:
            self._session.rollback()
            log.error(f"Error saving {self._model_class.__name__}: {e}")
            raise

    def get_by_id(self, id_value: str) -> Optional[T]:
        return self._session.query(self._model_class).filter_by(id=id_value).first()

    def get_all(self) -> List[T]:
        return self._session.query(self._model_class).all()

    def update(self, id_value: str, data: Dict[str, Any]) -> Optional[T]:
        try:
            instance = self.get_by_id(id_value)
            if instance:
                for key, value in data.items():
                    setattr(instance, key, value)
                self._session.commit()
                self._session.refresh(instance)
            return instance
        except Exception as e:
            self._session.rollback()
            log.error(f"Error updating {self._model_class.__name__}: {e}")
            raise

    def delete(self, id_value: str) -> bool:
        try:
            instance = self.get_by_id(id_value)
            if instance:
                self._session.delete(instance)
                self._session.commit()
                return True
            return False
        except Exception as e:
            self._session.rollback()
            log.error(f"Error deleting {self._model_class.__name__}: {e}")
            raise

    def close(self):
        self._session.close()
