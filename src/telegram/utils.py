import re
from typing import Optional

TICKET_PATTERN = re.compile(r"\[(TKT-\d+)\]")


def extract_ticket_code(text: str) -> Optional[str]:
    match = TICKET_PATTERN.search(text)
    return match.group(1) if match else None


def format_email_for_telegram(
    ticket_code: str,
    sender_name: str,
    sender_email: str,
    subject: str,
    body: str,
    attachment_info: str = "",
) -> str:
    max_body = 2000
    clean_body = re.sub(r"\s+", " ", body).strip() if body else ""
    if len(clean_body) > max_body:
        clean_body = clean_body[:max_body] + "..."

    lines = [
        f"<b>[{ticket_code}]</b>",
        f"\ud83d\udce7 <b>{subject}</b>",
        f"De: {sender_name} &lt;{sender_email}&gt;",
        "",
    ]

    if clean_body:
        lines.append(f"<blockquote>{clean_body}</blockquote>")

    if attachment_info:
        lines.append("")
        lines.append(attachment_info)

    lines.extend([
        "",
        "\u2500" * 20,
        "Responde a este mensaje para contestar el correo.",
        f"Incluye <code>[{ticket_code}]</code> en tu respuesta.",
    ])

    return "\n".join(lines)


def format_reply_for_email(original_subject: str, reply_body: str, sender_name: str) -> str:
    lines = [
        reply_body,
        "",
        "\u2500" * 20,
        "Respuesta enviada desde Telegram",
    ]
    return "\n".join(lines)
