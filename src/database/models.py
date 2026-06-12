import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column, String, Text, DateTime, Boolean, Integer,
    ForeignKey, Enum, JSON,
)
from sqlalchemy.dialects.sqlite import TEXT as SQLITE_TEXT
from sqlalchemy.orm import declarative_base, relationship
import enum

from src.utils.logger import logger_service

Base = declarative_base()
log = logger_service.get_logger(__name__)


def _uuid():
    return str(uuid.uuid4())


def _utcnow():
    return datetime.now(timezone.utc)


def _text_column():
    return Column(Text().with_variant(SQLITE_TEXT, "sqlite"), nullable=True)


class TicketStatus(str, enum.Enum):
    OPEN = "open"
    REPLIED = "replied"
    CLOSED = "closed"


class MessageDirection(str, enum.Enum):
    OUTGOING = "outgoing"
    INCOMING = "incoming"


class MessageSource(str, enum.Enum):
    OUTLOOK = "outlook"
    WHATSAPP = "whatsapp"


class ConversationStatus(str, enum.Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"


class Email(Base):
    __tablename__ = "emails"

    id = Column(String, primary_key=True, default=_uuid)
    entry_id = Column(String, unique=True, nullable=False, index=True)
    conversation_id = Column(String, nullable=True, index=True)
    sender_name = Column(String, nullable=True)
    sender_email = Column(String, nullable=False, index=True)
    subject = Column(String, nullable=True)
    body = _text_column()
    received_at = Column(DateTime, nullable=False)
    processed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=_utcnow)

    ticket = relationship("Ticket", back_populates="email", uselist=False)
    attachments = relationship("Attachment", back_populates="email", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Email(id={self.id}, subject={self.subject}, from={self.sender_email})>"


class Attachment(Base):
    __tablename__ = "attachments"

    id = Column(String, primary_key=True, default=_uuid)
    email_id = Column(String, ForeignKey("emails.id"), nullable=False)
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=True)
    size = Column(Integer, nullable=True)
    mime_type = Column(String, nullable=True)
    created_at = Column(DateTime, default=_utcnow)

    email = relationship("Email", back_populates="attachments")

    def __repr__(self):
        return f"<Attachment(id={self.id}, filename={self.filename})>"


class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(String, primary_key=True, default=_uuid)
    code = Column(String, unique=True, nullable=False, index=True)
    email_id = Column(String, ForeignKey("emails.id"), nullable=True)
    status = Column(String, default=TicketStatus.OPEN.value)
    whatsapp_chat_id = Column(String, nullable=True, index=True)
    created_at = Column(DateTime, default=_utcnow)
    closed_at = Column(DateTime, nullable=True)

    email = relationship("Email", back_populates="ticket", uselist=False,
                         foreign_keys=[email_id])
    messages = relationship("Message", back_populates="ticket", cascade="all, delete-orphan")
    conversations = relationship("Conversation", back_populates="ticket", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Ticket(id={self.id}, code={self.code}, status={self.status})>"


class Message(Base):
    __tablename__ = "messages"

    id = Column(String, primary_key=True, default=_uuid)
    ticket_id = Column(String, ForeignKey("tickets.id"), nullable=False)
    direction = Column(String, nullable=False)
    source = Column(String, nullable=False)
    content = _text_column()
    sent_at = Column(DateTime, default=_utcnow)
    metadata_json = Column(JSON, nullable=True)

    ticket = relationship("Ticket", back_populates="messages")

    def __repr__(self):
        return f"<Message(id={self.id}, direction={self.direction}, source={self.source})>"


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String, primary_key=True, default=_uuid)
    ticket_id = Column(String, ForeignKey("tickets.id"), nullable=False)
    email_entry_id = Column(String, nullable=False)
    last_activity = Column(DateTime, default=_utcnow)
    status = Column(String, default=ConversationStatus.ACTIVE.value)

    ticket = relationship("Ticket", back_populates="conversations")

    def __repr__(self):
        return (
            f"<Conversation(id={self.id}, ticket={self.ticket_id}, "
            f"status={self.status})>"
        )
