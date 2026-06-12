from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class TicketStatus:
    OPEN = "open"
    REPLIED = "replied"
    CLOSED = "closed"


class Ticket(BaseModel):
    id: str
    code: str
    email_id: str
    status: str = TicketStatus.OPEN
    whatsapp_chat_id: Optional[str] = None
    created_at: datetime
    closed_at: Optional[datetime] = None
