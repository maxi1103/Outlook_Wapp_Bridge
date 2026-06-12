from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database.models import Base, Email, Ticket, Message
from src.repositories.email_repository import EmailRepository
from src.repositories.ticket_repository import TicketRepository
from src.repositories.message_repository import MessageRepository


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    sess = Session()
    yield sess
    sess.close()


class TestEmailRepository:
    def test_save_and_find(self, session):
        now = datetime.now(timezone.utc)
        repo = EmailRepository(session)
        email = Email(
            entry_id="E1",
            sender_email="test@test.com",
            subject="Test",
            received_at=now,
        )
        saved = repo.save(email)
        assert saved.id is not None

        found = repo.get_by_entry_id("E1")
        assert found is not None
        assert found.subject == "Test"

    def test_get_unprocessed(self, session):
        now = datetime.now(timezone.utc)
        repo = EmailRepository(session)
        email1 = Email(entry_id="E2", sender_email="a@b.com", processed=False, received_at=now)
        email2 = Email(entry_id="E3", sender_email="c@d.com", processed=True, received_at=now)
        repo.save(email1)
        repo.save(email2)

        unprocessed = repo.get_unprocessed()
        assert len(unprocessed) == 1
        assert unprocessed[0].entry_id == "E2"


class TestTicketRepository:
    def test_create_and_find(self, session):
        repo = TicketRepository(session)
        ticket = Ticket(code="TKT-0001", email_id="e1")
        saved = repo.save(ticket)

        found = repo.get_by_code("TKT-0001")
        assert found is not None
        assert found.status == "open"

    def test_get_next_code_number(self, session):
        repo = TicketRepository(session)
        repo.save(Ticket(code="TKT-0001", email_id="e1"))
        repo.save(Ticket(code="TKT-0002", email_id="e2"))
        repo.save(Ticket(code="TKT-0005", email_id="e3"))

        next_num = repo.get_next_code_number("TKT")
        assert next_num == 6


class TestMessageRepository:
    def test_save_messages(self, session):
        repo = MessageRepository(session)
        msg1 = Message(
            ticket_id="t1",
            direction="outgoing",
            source="outlook",
            content="First",
        )
        msg2 = Message(
            ticket_id="t1",
            direction="incoming",
            source="whatsapp",
            content="Second",
        )
        repo.save(msg1)
        repo.save(msg2)

        msgs = repo.get_by_ticket_id("t1")
        assert len(msgs) == 2
        assert msgs[0].content == "First"
        assert msgs[1].content == "Second"
