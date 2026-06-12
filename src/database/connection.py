from pathlib import Path
from typing import Optional

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session, Session

from src.config.settings import ConfigManager


class DatabaseManager:
    _instance: Optional["DatabaseManager"] = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if hasattr(self, "_initialized") and self._initialized:
            return
        self._initialized = True
        self._config = ConfigManager()
        self._engine = None
        self._session_factory = None

    @property
    def engine(self):
        if self._engine is None:
            self._create_engine()
        return self._engine

    def _create_engine(self):
        db_type = self._config.get("database.type", "sqlite")

        if db_type == "sqlite":
            db_path = self._config.get("database.sqlite_path", "data/bridge.db")
            path = Path(db_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            database_url = f"sqlite:///{path.resolve()}"

        elif db_type == "postgresql":
            pg = self._config.get("database.postgresql", {})
            database_url = (
                f"postgresql://{pg.get('username')}:{pg.get('password')}"
                f"@{pg.get('host')}:{pg.get('port')}/{pg.get('database')}"
            )
        else:
            raise ValueError(f"Unsupported database type: {db_type}")

        extra_args = {}
        if db_type == "sqlite":
            extra_args["connect_args"] = {"check_same_thread": False}

        self._engine = create_engine(
            database_url,
            echo=self._config.get("database.echo", False),
            pool_size=self._config.get("database.pool_size", 5),
            **extra_args,
        )

        self._session_factory = scoped_session(
            sessionmaker(bind=self._engine, autoflush=False, expire_on_commit=False)
        )

    def get_session(self) -> Session:
        return self.session_factory()

    @property
    def session_factory(self):
        if self._session_factory is None:
            self._create_engine()
        return self._session_factory

    def init_db(self):
        from src.database.models import Base
        Base.metadata.create_all(self.engine)

    def dispose(self):
        if self._engine:
            self._engine.dispose()
            self._engine = None
            self._session_factory = None


db_manager = DatabaseManager()
