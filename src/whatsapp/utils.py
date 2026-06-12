import re
from typing import Optional

TICKET_PATTERN = re.compile(r"\[(TKT-\d+)\]")


def extract_ticket_code(text: str) -> Optional[str]:
    match = TICKET_PATTERN.search(text)
    if match:
        return match.group(1)
    return None


def format_email_for_whatsapp(
    ticket_code: str,
    sender_name: str,
    sender_email: str,
    subject: str,
    body: str,
    attachment_info: str = "",
) -> str:
    lines = [
        f"[{ticket_code}]",
        f"📧 {subject}",
        f"De: {sender_name} <{sender_email}>",
        "",
    ]

    if body:
        max_body = 2000
        clean_body = re.sub(r"\s+", " ", body).strip()
        if len(clean_body) > max_body:
            clean_body = clean_body[:max_body] + "..."
        lines.append(clean_body)

    if attachment_info:
        lines.append("")
        lines.append(attachment_info)

    lines.append("")
    lines.append(f"---")
    lines.append(f"Responde a este mensaje para contestar el correo.")
    lines.append(f"Incluye el [{ticket_code}] en tu respuesta.")

    return "\n".join(lines)


def format_reply_for_email(original_subject: str, reply_body: str, sender_name: str) -> str:
    lines = [
        reply_body,
        "",
        "---",
        f"Respuesta enviada desde WhatsApp",
    ]
    return "\n".join(lines)
