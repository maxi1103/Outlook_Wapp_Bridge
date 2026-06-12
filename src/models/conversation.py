from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ConversationStatus:
    ACTIVE = "active"
    ARCHIVED = "archived"


class Conversation(BaseModel):
    id: str
    ticket_id: str
    email_entry_id: str
    last_activity: datetime
    status: str = ConversationStatus.ACTIVE
