# Outlook-WhatsApp Bridge - Architectural Design

## System Overview

Puente bidireccional entre Microsoft Outlook y WhatsApp que permite:
- Detectar correos entrantes en Outlook y reenviarlos a WhatsApp
- Recibir respuestas desde WhatsApp y contestar el correo original manteniendo el hilo

---

## 1. Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        WINDOWS OS                               │
│                                                                  │
│  ┌──────────────┐    ┌──────────────────┐    ┌──────────────┐   │
│  │   Microsoft   │    │   Python Bridge  │    │  WhatsApp    │   │
│  │   Outlook     │◄──►│   Application    │◄──►│  Web / API   │   │
│  │   (COM)       │    │                  │    │              │   │
│  └──────────────┘    │  ┌──────────────┐ │    └──────────────┘   │
│                       │  │   SQLite     │ │                       │
│                       │  │   (datos)    │ │                       │
│                       │  └──────────────┘ │                       │
│                       └──────────────────┘                       │
└─────────────────────────────────────────────────────────────────┘
```

## 2. Flow Diagrams

### 2.1. Email → WhatsApp Flow

```
Outlook Folder ─► NewEmail Event
      │
      ├─► Extract: EntryID, From, Subject, Body, Attachments
      ├─► Generate TicketID (UUID)
      ├─► Store in DB (emails, conversations)
      ├─► Format message for WhatsApp
      └─► Send via WhatsApp Web/API
              │
              ▼
         WhatsApp Message
      [Ticket: ABC-123] Asunto: ...
      De: remitente@correo.com
      Cuerpo: ...
```

### 2.2. WhatsApp → Email Reply Flow

```
WhatsApp Message Received
      │
      ├─► Extract TicketID from message
      ├─► Lookup original email by TicketID
      ├─► Get EntryID from DB
      ├─► Open Outlook item by EntryID
      ├─► Call mail.Reply()
      ├─► Set body with WhatsApp response
      ├─► Send reply
      └─► Update conversation status in DB
```

## 3. Sequence Diagram

```
Outlook          Python Bridge          DB (SQLite)        WhatsApp
   │                  │                     │                 │
   │──NewEmailEvent──►│                     │                 │
   │                  │──Store Email────────►│                 │
   │                  │──Create Ticket──────►│                 │
   │                  │                     │                 │
   │                  │──Send Message─────────────────────────►│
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
┌──────────────────────────────────────────────────────────────────────┐
│                        CLASS DIAGRAM                                 │
└──────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────┐
│      ConfigManager          │ (Singleton)
│─────────────────────────────│
│ + get(key): Any             │
│ + set(key, value): void     │
│ + load(): void              │
│ + save(): void              │
└─────────────────────────────┘
            ▲
            │
┌─────────────────────────────┐
│       LoggerService         │ (Singleton)
│─────────────────────────────│
│ + info(msg): void           │
│ + error(msg): void          │
│ + warning(msg): void        │
│ + debug(msg): void          │
│ + setup(): void             │
└─────────────────────────────┘

┌─────────────────────────────┐
│     DatabaseManager         │ (Singleton)
│─────────────────────────────│
│ - engine: Engine            │
│ - session: Session          │
│ + get_session(): Session    │
│ + init_db(): void           │
│ + migrate(): void           │
└─────────────────────────────┘

┌─────────────────────────────┐      ┌─────────────────────────────┐
│     OutlookMonitor          │      │      WhatsAppService        │
│─────────────────────────────│      │─────────────────────────────│
│ - outlook_app: Application  │      │ - client: Client            │
│ - namespace: Namespace      │      │ + connect(): void           │
│ + start_monitoring(): void  │      │ + disconnect(): void        │
│ + stop_monitoring(): void   │      │ + send_message(chat_id,     │
│ - on_item_add(item): void   │      │     msg): bool              │
│ + is_connected(): bool      │      │ + on_message(callback): void│
│ + reconnect(): void         │      │ + is_connected(): bool      │
└─────────────────────────────┘      │ + reconnect(): void         │
            │                        └─────────────────────────────┘
            │                                   │
            ▼                                   ▼
┌─────────────────────────────┐      ┌─────────────────────────────┐
│      OutlookService         │      │   WhatsAppWebProvider       │
│─────────────────────────────│      │─────────────────────────────│
│ + get_inbox(): Folder       │      │ - page: Page                │
│ + get_item(entry_id):       │      │ + connect(): void           │
│     MailItem                │      │ + send_message(): bool      │
│ + extract_email(item):      │      │ + on_message(): void        │
│     EmailData               │      │ + disconnect(): void        │
│ + reply_to_email(item,      │      └─────────────────────────────┘
│     body): bool             │
│ + get_unread_emails(): list │      ┌─────────────────────────────┐
│ + get_mailbox(): Folder     │      │   WhatsAppBusinessProvider  │ (Future)
└─────────────────────────────┘      │─────────────────────────────│
                                     │ + connect(): void           │
┌─────────────────────────────┐      │ + send_message(): bool      │
│    ConversationManager      │      │ + on_message(): void        │
│─────────────────────────────│      └─────────────────────────────┘
│ + process_incoming_email(   │
│     email): Ticket          │      ┌─────────────────────────────┐
│ + process_whatsapp_reply(   │      │     TicketManager           │
│     msg): bool              │      │─────────────────────────────│
│ + get_ticket(id): Ticket    │      │ + create_ticket(email_id):  │
│ + get_conversation(id):     │      │     Ticket                  │
│     Conversation            │      │ + get_ticket(id): Ticket    │
│ + get_history(email): list  │      │ + close_ticket(id): void    │
└─────────────────────────────┘      │ + get_active_tickets():list │
            │                        └─────────────────────────────┘
            │
            ▼
┌─────────────────────────────┐      ┌─────────────────────────────┐
│    EmailRepository          │      │   MessageRepository         │
│─────────────────────────────│      │─────────────────────────────│
│ + save(email): Email        │      │ + save(msg): Message        │
│ + get_by_id(id): Email      │      │ + get_by_id(id): Message    │
│ + get_by_entry_id(eid):     │      │ + get_by_ticket(tid): list  │
│     Email                   │      │ + get_history(email): list  │
│ + update(id, data): void    │      └─────────────────────────────┘
│ + list_all(): list          │
└─────────────────────────────┘      ┌─────────────────────────────┐
            │                        │   ConversationRepository    │
            ▼                        │─────────────────────────────│
┌─────────────────────────────┐      │ + save(conv): Conversation  │
│    AttachmentRepository     │      │ + get_by_id(id): Conv       │
│─────────────────────────────│      │ + get_by_ticket(tid): Conv  │
│ + save(att): Attachment     │      │ + update_status(id): void   │
│ + get_by_email(eid): list   │      └─────────────────────────────┘
│ + get_file_path(att): str   │
└─────────────────────────────┘
```

## 5. Folder Structure

```
/Outlook_Wapp_Bridge
├── src/
│   ├── __init__.py
│   ├── main.py                    # Entry point
│   │
│   ├── config/
│   │   ├── __init__.py
│   │   ├── settings.py            # ConfigManager - Singleton
│   │   └── config.yaml            # YAML configuration file
│   │
│   ├── database/
│   │   ├── __init__.py
│   │   ├── connection.py          # DatabaseManager - Singleton
│   │   ├── models.py              # SQLAlchemy ORM models
│   │   └── migrations/            # Alembic migrations (future)
│   │       └── ...
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── email_data.py          # Pydantic models for Email
│   │   ├── whatsapp_message.py    # Pydantic models for WhatsApp
│   │   ├── ticket.py              # Ticket model
│   │   └── conversation.py        # Conversation model
│   │
│   ├── outlook/
│   │   ├── __init__.py
│   │   ├── monitor.py             # OutlookMonitor
│   │   ├── service.py             # OutlookService
│   │   └── utils.py               # Outlook helper functions
│   │
│   ├── whatsapp/
│   │   ├── __init__.py
│   │   ├── service.py             # WhatsAppService (abstract base)
│   │   ├── providers/
│   │   │   ├── __init__.py
│   │   │   ├── web_provider.py    # WhatsAppWebProvider
│   │   │   └── business_api.py    # WhatsAppBusinessProvider (future)
│   │   └── utils.py               # WhatsApp helpers
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── conversation_manager.py # ConversationManager
│   │   ├── ticket_manager.py      # TicketManager
│   │   └── report_service.py      # ReportService
│   │
│   ├── handlers/
│   │   ├── __init__.py
│   │   ├── email_handler.py       # Processes incoming emails
│   │   └── message_handler.py     # Processes WhatsApp replies
│   │
│   ├── repositories/
│   │   ├── __init__.py
│   │   ├── base.py                # BaseRepository (generic CRUD)
│   │   ├── email_repository.py    # EmailRepository
│   │   ├── message_repository.py  # MessageRepository
│   │   ├── ticket_repository.py   # TicketRepository
│   │   ├── conversation_repository.py
│   │   └── attachment_repository.py
│   │
│   └── utils/
│       ├── __init__.py
│       ├── logger.py              # LoggerService
│       ├── formatter.py           # Message formatting
│       └── validators.py          # Input validation
│
├── logs/                          # Log files
├── data/                          # SQLite DB, attachments cache
├── tests/
│   ├── __init__.py
│   ├── test_outlook.py
│   ├── test_whatsapp.py
│   ├── test_database.py
│   └── test_conversation.py
│
├── scripts/
│   ├── install_service.ps1        # Windows service installation
│   └── run.sh
│
├── requirements.txt
├── setup.py
├── README.md
└── ARCHITECTURE.md
```

## 6. Design Patterns

| Pattern | Where | Why |
|---------|-------|-----|
| **Singleton** | ConfigManager, LoggerService, DatabaseManager | Una única instancia global de configuración, logging y DB |
| **Observer** | OutlookMonitor | Observable que notifica cuando llegan nuevos emails |
| **Repository** | EmailRepository, MessageRepository, etc. | Abstracción de la capa de datos |
| **Factory / Strategy** | WhatsAppService → Providers | Permite cambiar entre WhatsApp Web y Business API sin afectar el resto |
| **Dependency Injection** | Handlers reciben Services vía constructor | Facilita testing y desacoplamiento |
| **Template Method** | BaseRepository | Define operaciones CRUD genéricas |
| **Facade** | OutlookService | Simplifica la complejidad de la API COM de Outlook |

## 7. Libraries

| Library | Purpose | Why |
|---------|---------|-----|
| `pywin32` | Outlook COM automation | Única forma madura de interactuar con Outlook en Windows |
| `playwright` | WhatsApp Web automation | Más estable que Selenium; soporta stealth mode |
| `sqlalchemy` | ORM + Database abstraction | Migración sencilla SQLite → PostgreSQL |
| `alembic` | Database migrations | Migraciones versionadas |
| `pydantic` | Data validation & serialization | Tipado fuerte, modelos autocontenidos |
| `loguru` | Logging | Más simple y potente que logging estándar |
| `pyyaml` | Configuration files | YAML es más legible que JSON para config |
| `schedule` | Background tasks | Ligero para tareas periódicas |
| `apscheduler` | Advanced scheduling | Para versión empresarial |
| `cryptography` | Sensitive data encryption | Almacenar tokens seguros |
| `psycopg2-binary` | PostgreSQL driver | Futura migración |
| `pytest` | Testing | Testing profesional |
| `fastapi` | Web interface (future) | API REST futura |
| `openai / langchain` | AI suggestions (future) | Respuestas inteligentes |

## 8. WhatsApp Provider Comparison

| Feature | WhatsApp Business API | whatsapp-web.js | Playwright (Web) |
|---------|---------------------|-----------------|-------------------|
| **Official** | ✅ Sí | ❌ No | ❌ No |
| **Cost** | $$$ | Free | Free |
| **Setup** | Complejo (Meta Business) | Moderado | Simple |
| **Stability** | Alta | Media | Media-Alta |
| **Message history** | ✅ 24h | ❌ | ❌ |
| **Templates** | ✅ | ❌ | ❌ |
| **Ban risk** | Ninguno | Alto | Medio |
| **Python native** | Vía API HTTP | Requiere Node.js | ✅ Vía playwright |
| **Multi-device** | ✅ | ✅ | ✅ |

### Recommendation for v1
Usar **Playwright** para WhatsApp Web. Es Python nativo, no requiere Node.js, y tiene buen soporte multi-dispositivo. Para versión empresarial, migrar a WhatsApp Business API.

## 9. Database Schema (SQLAlchemy)

```python
# Core tables

emails:
  id: UUID (PK)
  entry_id: str (Outlook EntryID) [UNIQUE]
  sender_name: str
  sender_email: str
  subject: str
  body: text
  received_at: datetime
  processed: bool
  ticket_id: UUID (FK → tickets)
  created_at: datetime

attachments:
  id: UUID (PK)
  email_id: UUID (FK → emails)
  filename: str
  file_path: str
  size: int
  mime_type: str

tickets:
  id: UUID (PK)
  code: str (ej: "TKT-0001")
  email_id: UUID (FK → emails)
  status: enum (open, replied, closed)
  whatsapp_chat_id: str
  created_at: datetime
  closed_at: datetime

messages:
  id: UUID (PK)
  ticket_id: UUID (FK → tickets)
  direction: enum (outgoing, incoming)
  source: enum (outlook, whatsapp)
  content: text
  sent_at: datetime
  metadata: JSON

conversations:
  id: UUID (PK)
  ticket_id: UUID (FK → tickets)
  email_entry_id: str
  last_activity: datetime
  status: enum (active, archived)
```

## 10. Implementation Plan (Phased)

### Phase 1 — MVP (Core)
- [ ] Project structure and configuration
- [ ] SQLite database with SQLAlchemy
- [ ] Email data extraction from Outlook (prueba manual)
- [ ] WhatsApp Web connection (Playwright)
- [ ] Send email → WhatsApp manually
- [ ] Basic logging

### Phase 2 — Automation
- [ ] OutlookMonitor with event detection
- [ ] Automatic email forwarding
- [ ] Receive WhatsApp replies
- [ ] Reply to original Outlook email
- [ ] Ticket system
- [ ] Conversation history
- [ ] Auto-reconnection

### Phase 3 — Production
- [ ] Error handling & retry logic
- [ ] Log rotation and reporting
- [ ] Windows Service integration
- [ ] Configuration UI (basic)
- [ ] Performance optimization

### Phase 4 — Enterprise
- [ ] PostgreSQL migration
- [ ] WhatsApp Business API
- [ ] FastAPI + React web interface
- [ ] AI-powered response suggestions
- [ ] Multi-user support
- [ ] Advanced reporting

## 11. Error Handling Strategy

```
OutlookConnectionError → Retry(3, exponential backoff) → Log + Alert
WhatsAppConnectionError → Retry → QR Re-scan → Log + Alert
DatabaseError → Rollback → Retry → Log
MessageParseError → Log + Skip (with notification)
UnknownError → Log + StackTrace + Notification
```

### Reconnection Strategy
```
On connection loss:
1. Wait 5s → Reconnect
2. Failure → Wait 15s → Reconnect
3. Failure → Wait 30s → Reconnect
4. Failure → Wait 60s → Reconnect
5. Continue with 60s interval until success
```
