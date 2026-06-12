from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class AttachmentData(BaseModel):
    filename: str
    file_path: Optional[str] = None
    size: Optional[int] = None
    mime_type: Optional[str] = None


class EmailData(BaseModel):
    entry_id: str
    conversation_id: Optional[str] = None
    sender_name: Optional[str] = None
    sender_email: str
    subject: Optional[str] = None
    body: Optional[str] = None
    received_at: datetime
    attachments: List[AttachmentData] = Field(default_factory=list)
    raw_item: object = None
