import pytest

from src.telegram.utils import extract_ticket_code, format_email_for_telegram


class TestExtractTicketCode:
    def test_valid_ticket_code(self):
        text = "Hello [TKT-0001] this is a test"
        assert extract_ticket_code(text) == "TKT-0001"

    def test_no_ticket_code(self):
        text = "Hello, no ticket here"
        assert extract_ticket_code(text) is None

    def test_multiple_codes(self):
        text = "[TKT-0001] and [TKT-0002]"
        assert extract_ticket_code(text) == "TKT-0001"

    def test_code_in_brackets(self):
        text = "Please respond with [TKT-0042]"
        assert extract_ticket_code(text) == "TKT-0042"


class TestFormatEmailForTelegram:
    def test_basic_format(self):
        result = format_email_for_telegram(
            ticket_code="TKT-0001",
            sender_name="John",
            sender_email="john@test.com",
            subject="Hello",
            body="This is the body",
        )
        assert "[TKT-0001]" in result
        assert "john@test.com" in result
        assert "Hello" in result
        assert "This is the body" in result

    def test_with_attachments(self):
        result = format_email_for_telegram(
            ticket_code="TKT-0002",
            sender_name="Jane",
            sender_email="jane@test.com",
            subject="Report",
            body="See attached",
            attachment_info="📎 Adjuntos: report.pdf, image.png",
        )
        assert "report.pdf" in result
