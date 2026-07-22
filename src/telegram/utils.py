import html
import re
from typing import Optional

TICKET_PATTERN = re.compile(r"\[(TKT-\d+)\]")


def extract_ticket_code(text: str) -> Optional[str]:
    match = TICKET_PATTERN.search(text)
    return match.group(1) if match else None


def _sanitize_for_telegram(text: str) -> str:
    if not text:
        return ""
    return text.encode("utf-8", errors="replace").decode("utf-8")


def format_email_for_telegram(
    ticket_code: str,
    sender_name: str,
    sender_email: str,
    subject: str,
    body: str,
    attachment_info: str = "",
) -> str:
    max_body = 2000
    clean_body = _sanitize_for_telegram(body) if body else ""
    clean_body = re.sub(r"\s+", " ", clean_body).strip()
    if len(clean_body) > max_body:
        clean_body = clean_body[:max_body] + "..."

    safe_name = html.escape(sender_name)
    safe_email = html.escape(sender_email)
    safe_subject = html.escape(subject)

    lines = [
        f"<b>[{ticket_code}]</b>",
        f"\U0001F4E7 <b>{safe_subject}</b>",
        f"De: {safe_name} &lt;{safe_email}&gt;",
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

    return _sanitize_for_telegram("\n".join(lines))


def format_reply_for_email(original_subject: str, reply_body: str, sender_name: str) -> str:
    lines = [
        reply_body,
        "",
        "\u2500" * 20,
        "Respuesta enviada desde Telegram",
    ]
    return "\n".join(lines)
