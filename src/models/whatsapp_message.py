from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class WhatsAppMessage(BaseModel):
    id: str
    chat_id: str
    sender_name: Optional[str] = None
    sender_phone: Optional[str] = None
    body: str
    timestamp: datetime
    is_from_me: bool = False
    has_ticket: bool = False
    ticket_code: Optional[str] = None
    quoted_msg_id: Optional[str] = None
