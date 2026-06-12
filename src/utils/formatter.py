import re
from datetime import datetime
from typing import Optional


def truncate_text(text: str, max_length: int = 1000) -> str:
    if not text:
        return ""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if len(cleaned) > max_length:
        return cleaned[:max_length] + "..."
    return cleaned


def format_datetime(dt: datetime, fmt: str = "%Y-%m-%d %H:%M") -> str:
    if dt:
        return dt.strftime(fmt)
    return "Unknown"


def extract_ticket_code_from_body(body: str) -> Optional[str]:
    match = re.search(r"\[(TKT-\d+)\]", body)
    return match.group(1) if match else None


def remove_ticket_code(body: str) -> str:
    return re.sub(r"\[TKT-\d+\]\s*", "", body).strip()
