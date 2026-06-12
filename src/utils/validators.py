import re
from typing import Optional


def validate_email(email: str) -> bool:
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    return bool(re.match(pattern, email))


def validate_phone(phone: str) -> bool:
    digits = re.sub(r"\D", "", phone)
    return len(digits) >= 7


def validate_ticket_code(code: str) -> bool:
    pattern = r"^TKT-\d{4,}$"
    return bool(re.match(pattern, code))


def safe_string(value: Optional[str], max_length: int = 5000) -> str:
    if not value:
        return ""
    return str(value)[:max_length]
