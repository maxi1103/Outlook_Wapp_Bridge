# Outlook-WhatsApp Bridge

Puente bidireccional entre Microsoft Outlook y WhatsApp. Detecta correos entrantes en Outlook, los reenvía a WhatsApp, y permite responder desde WhatsApp manteniendo el hilo de conversación original.

## Arquitectura

```
Outlook ──► Python Bridge ──► WhatsApp
   ▲                            │
   └─────────── Reply ◄─────────┘
```

## Características

- Detección automática de correos entrantes en Outlook (COM / pywin32)
- Extracción de remitente, asunto, cuerpo, adjuntos y EntryID
- Envío del correo a WhatsApp con código de ticket único (`[TKT-0001]`)
- Recepción de respuestas desde WhatsApp y reenvío como Reply en Outlook
- Persistencia del historial de conversaciones en SQLite
- Reconexión automática ante pérdida de conexión
- Reportes diarios de actividad

## Requisitos

- Windows 10/11
- Python 3.10+
- Microsoft Outlook instalado y configurado
- Cuenta de WhatsApp activa

## Instalación

```bash
# Clonar el repositorio
git clone https://github.com/maxi1103/Outlook_Wapp_Bridge.git
cd Outlook_Wapp_Bridge

# Instalar dependencias
pip install -r requirements.txt

# Instalar Chromium para Playwright (WhatsApp Web)
playwright install chromium
```

## Configuración

Editar `src/config/config.yaml`:

```yaml
whatsapp:
  provider: web                      # web | business_api
  target_chat_id: "NombreContacto"   # Nombre o número del chat en WhatsApp

outlook:
  poll_interval_seconds: 10          # Cada cuánto revisar nuevos correos
  mark_as_read: true
```

## Uso

```bash
python src/main.py
```

En la primera ejecución se abrirá Chromium con WhatsApp Web para escanear el código QR. La sesión se guarda y no es necesario repetirlo.

## Estructura del proyecto

```
src/
├── main.py                      # Orquestador principal
├── config/                      # Configuración (YAML + Settings)
├── database/                    # SQLAlchemy ORM + Connection
├── models/                      # Pydantic models
├── outlook/                     # Outlook COM service + monitor
├── whatsapp/                    # WhatsApp providers (Web + Business API)
├── services/                    # TicketManager, ConversationManager, Reports
├── handlers/                    # Email y Message handlers
├── repositories/                # Capa de datos (Repository pattern)
└── utils/                       # Logger, formatter, validators
```

## Base de datos

Por defecto usa **SQLite** (`data/bridge.db`). Para migrar a PostgreSQL, cambiar en `config.yaml`:

```yaml
database:
  type: postgresql
```

## Providers de WhatsApp

| Provider | Costo | Requisitos | Estabilidad |
|----------|-------|------------|-------------|
| Web (Playwright) | Gratis | Solo WhatsApp | Media |
| Business API | Paga | Cuenta Meta Business | Alta |

## Plan de implementación

- **Fase 1** ✅ Estructura, BD, configuración
- **Fase 2** Automatización, monitoreo continuo, reconexión
- **Fase 3** Servicio de Windows, reportes, optimización
- **Fase 4** Interfaz web (FastAPI + React), IA para sugerencias

## Licencia

MIT
