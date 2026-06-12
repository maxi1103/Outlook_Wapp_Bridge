from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database.models import Base, Email, Ticket, Message, Conversation


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


class TestEmailModel:
    def test_create_email(self, db_session):
        now = datetime.now(timezone.utc)
        email = Email(
            entry_id="ENTRY123",
            sender_name="John Doe",
            sender_email="john@example.com",
            subject="Test Subject",
            body="Test body content",
            received_at=now,
        )
        db_session.add(email)
        db_session.commit()

        saved = db_session.query(Email).filter_by(entry_id="ENTRY123").first()
        assert saved is not None
        assert saved.sender_email == "john@example.com"
        assert saved.subject == "Test Subject"
        assert saved.processed is False

    def test_email_ticket_relationship(self, db_session):
        now = datetime.now(timezone.utc)
        email = Email(
            entry_id="ENTRY456",
            sender_email="jane@example.com",
            subject="Test",
            received_at=now,
        )
        db_session.add(email)
        db_session.commit()

        ticket = Ticket(
            code="TKT-0001",
            email_id=email.id,
            whatsapp_chat_id="1234567890@s.whatsapp.net",
        )
        db_session.add(ticket)
        db_session.commit()

        assert ticket.email_id == email.id
        assert ticket.email.subject == "Test"


class TestTicketModel:
    def test_create_ticket(self, db_session):
        ticket = Ticket(code="TKT-0001", email_id="some-id")
        db_session.add(ticket)
        db_session.commit()

        saved = db_session.query(Ticket).filter_by(code="TKT-0001").first()
        assert saved is not None
        assert saved.status == "open"


class TestMessageModel:
    def test_create_message(self, db_session):
        ticket = Ticket(code="TKT-0002", email_id="some-id")
        db_session.add(ticket)
        db_session.commit()

        msg = Message(
            ticket_id=ticket.id,
            direction="outgoing",
            source="outlook",
            content="Test message",
        )
        db_session.add(msg)
        db_session.commit()

        saved = db_session.query(Message).filter_by(ticket_id=ticket.id).first()
        assert saved is not None
        assert saved.direction == "outgoing"


class TestConversationModel:
    def test_create_conversation(self, db_session):
        ticket = Ticket(code="TKT-0003", email_id="some-id")
        db_session.add(ticket)
        db_session.commit()

        conv = Conversation(
            ticket_id=ticket.id,
            email_entry_id="ENTRY789",
        )
        db_session.add(conv)
        db_session.commit()

        saved = db_session.query(Conversation).filter_by(ticket_id=ticket.id).first()
        assert saved is not None
        assert saved.status == "active"
