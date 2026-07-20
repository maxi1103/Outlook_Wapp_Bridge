# Outlook-Telegram Bridge - Architectural Design

## System Overview

Puente bidireccional entre Microsoft Outlook y Telegram que permite:
- Detectar correos entrantes en Outlook y reenviarlos a Telegram
- Recibir respuestas desde Telegram y contestar el correo original manteniendo el hilo

---

## 1. Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        WINDOWS OS                               │
│                                                                  │
│  ┌──────────────┐    ┌──────────────────┐    ┌──────────────┐   │
│  │   Microsoft   │    │   Python Bridge  │    │   Telegram   │   │
│  │   Outlook     │◄──►│   Application    │◄──►│   Bot API    │   │
│  │   (COM)       │    │                  │    │              │   │
│  └──────────────┘    │  ┌──────────────┐ │    └──────────────┘   │
│                       │  │   SQLite     │ │                       │
│                       │  │   (datos)    │ │                       │
│                       │  └──────────────┘ │                       │
│                       └──────────────────┘                       │
└─────────────────────────────────────────────────────────────────┘
```

## 2. Flow Diagrams

### 2.1. Email → Telegram Flow

```
Outlook Folder ─► NewEmail Event
      │
      ├─► Extract: EntryID, From, Subject, Body, Attachments
      ├─► Generate TicketID (UUID + TKT-XXXX)
      ├─► Store in DB (emails, conversations)
      ├─► Format message for Telegram (HTML)
      └─► Send via Telegram Bot
              │
              ▼
         Telegram Message
      [TKT-0001] Asunto: ...
      De: remitente@correo.com
      Cuerpo: ...
```

### 2.2. Telegram → Email Reply Flow

```
Telegram Message Received
      │
      ├─► Extract TicketID from message text
      ├─► Lookup original email by TicketID
      ├─► Get EntryID from DB
      ├─► Open Outlook item by EntryID
      ├─► Call mail.Reply()
      ├─► Set body with Telegram response
      ├─► Send reply
      └─► Update conversation status in DB
```

## 3. Sequence Diagram

```
Outlook          Python Bridge          DB (SQLite)        Telegram
   │                  │                     │                 │
   │──NewEmailEvent──►│                     │                 │
   │                  │──Store Email────────►│                 │
   │                  │──Create Ticket──────►│                 │
   │                  │                     │                 │
   │                  │──Send Message (HTML)──────────────────►│
   │                  │                     │                 │
   │                  │                     │                 │
   │                  │◄──Receive Reply────────────────────────│
   │                  │                     │                 │
   │                  │──Query Ticket───────►│                 │
   │                  │◄──EntryID────────────│                 │
   │                  │                     │                 │
   │──GetItemByID────►│                     │                 │
   │◄──MailItem───────│                     │                 │
   │                  │                     │                 │
   │                  │──mail.Reply()──────►│                 │
   │◄──Reply Created──│                     │                 │
   │                  │                     │                 │
   │──Reply.Send()───►│                     │                 │
   │                  │──Update Status──────►│                 │
```

## 4. Class Diagram

```
┌─────────────────────────────┐
│      ConfigManager          │ (Singleton)
│─────────────────────────────│
│ + get(key): Any             │
│ + get_secret(env_key): Any  │ ← reads from .env
│ + set(key, value): void     │
└─────────────────────────────┘
            ▲
            │
┌─────────────────────────────┐
│       LoggerService         │ (Singleton, loguru)
└─────────────────────────────┘

┌─────────────────────────────┐
│     DatabaseManager         │ (Singleton, SQLAlchemy)
└─────────────────────────────┘

┌─────────────────────────────┐      ┌─────────────────────────────┐
│     OutlookMonitor          │      │    TelegramBotService       │
│─────────────────────────────│      │─────────────────────────────│
│ - outlook_app: Application  │      │ - bot: Application          │
│ + start_monitoring(): void  │      │ + connect(): bool           │
│ + on_email_received(cb)     │      │ + send_message(chat_id,     │
│ + reconnect(): void         │      │     text, HTML): bool       │
└─────────────────────────────┘      │ + on_message(callback)      │
            │                        │ + on /start command         │
            ▼                        └─────────────────────────────┘
┌─────────────────────────────┘
│      OutlookService         │
│─────────────────────────────│
│ + get_item(entry_id): item  │
│ + reply_to_email(item,body) │
└─────────────────────────────┘

┌─────────────────────────────┐
│    ConversationManager      │
│─────────────────────────────│
│ + process_incoming_email()  │
│ + process_incoming_reply()  │
│ + get_email_by_ticket_code()│
└─────────────────────────────┘
            │
            ▼
┌─────────────────────────────┐
│      TicketManager          │
│─────────────────────────────│
│ + create_ticket(): Ticket   │
│ + get_ticket_by_code():     │
└─────────────────────────────┘

┌─────────────────────────────┐
│  Email / Message / Ticket   │
│  Attachment / Conversation  │
│      Repositories           │ (Repository pattern)
└─────────────────────────────┘
```

## 5. Folder Structure

```
/Outlook_Telegram_Bridge
├── src/
│   ├── main.py                    # Entry point
│   ├── config/
│   │   ├── settings.py            # ConfigManager — Singleton
│   │   └── config.yaml            # YAML (non-sensitive defaults)
│   ├── database/
│   │   ├── connection.py          # DatabaseManager — Singleton
│   │   └── models.py              # SQLAlchemy ORM
│   ├── models/
│   │   ├── email_data.py          # Pydantic EmailData
│   │   ├── telegram_message.py    # Pydantic TelegramMessage
│   │   ├── ticket.py
│   │   └── conversation.py
│   ├── outlook/
│   │   ├── monitor.py             # OutlookMonitor (polling)
│   │   ├── service.py             # OutlookService (COM)
│   │   └── utils.py
│   ├── telegram/
│   │   ├── service.py             # TelegramBotService
│   │   └── utils.py               # Formatters + ticket extraction
│   ├── services/
│   │   ├── conversation_manager.py
│   │   ├── ticket_manager.py
│   │   └── report_service.py
│   ├── handlers/
│   │   ├── email_handler.py       # Outlook → Telegram
│   │   └── message_handler.py     # Telegram → Outlook Reply
│   ├── repositories/              # 6 repos (Repository pattern)
│   └── utils/
│       ├── logger.py              # loguru singleton
│       ├── formatter.py
│       └── validators.py
├── tests/
├── .env.example                   # Template for secrets
├── .gitignore
└── requirements.txt
```

## 6. Design Patterns

| Pattern | Where | Why |
|---------|-------|------|
| **Singleton** | ConfigManager, LoggerService, DatabaseManager | Una única instancia global |
| **Observer** | OutlookMonitor | Callbacks cuando llegan emails |
| **Repository** | 6 repositorios | Abstracción de BD |
| **Strategy** | Telegram vs WhatsApp providers | Intercambiables via config |
| **Template Method** | BaseRepository | CRUD genérico |

## 7. Libraries

| Library | Purpose |
|---------|---------|
| `pywin32` | Outlook COM automation |
| `python-telegram-bot` | Telegram Bot API (polling nativo) |
| `sqlalchemy` | ORM (SQLite / PostgreSQL) |
| `pydantic` | Data validation |
| `loguru` | Logging |
| `pyyaml` | Config files |
| `python-dotenv` | Load secrets from `.env` |
| `cryptography` | Future: encrypt stored tokens |

## 8. Secrets Management

```
# .env — NEVER committed to git
TELEGRAM_BOT_TOKEN=123456:ABC-DEF...
TELEGRAM_TARGET_CHAT_ID=-1001234567890
DATABASE_PASSWORD=secret123
```

Access in code:
```python
config.get("telegram.target_chat_id")     # from config.yaml
config.get_secret("TELEGRAM_BOT_TOKEN")   # from .env
```

## 9. Database Schema (SQLAlchemy)

```
emails:        id, entry_id, sender, subject, body, received_at, processed
attachments:   id, email_id, filename, size, mime_type
tickets:       id, code (TKT-XXXX), email_id, status, whatsapp_chat_id
messages:      id, ticket_id, direction, source, content, sent_at
conversations: id, ticket_id, email_entry_id, last_activity, status
```

## 10. Implementation Plan

### Phase 1 — ✅ MVP
- Project structure, config, DB, logging
- Outlook email extraction (manual test)
- Telegram bot connection (polling)
- Send email → Telegram
- Basic tests

### Phase 2 — In Progress
- OutlookMonitor with auto-detection
- Automatic email forwarding
- Receive Telegram replies
- Reply to original Outlook email
- Ticket system + conversation history
- Auto-reconnection

### Phase 3 — Production
- Error handling & retry logic
- Log rotation and reporting
- Windows Service integration
- Daily reports

### Phase 4 — Enterprise
- PostgreSQL migration
- Web interface (FastAPI + React)
- AI-powered response suggestions
- Multi-user support
