from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class TelegramMessage(BaseModel):
    message_id: int
    chat_id: int
    chat_title: str = ""
    sender_name: str = ""
    sender_id: int = 0
    text: str
    date: datetime
    ticket_code: Optional[str] = None
