# Outlook-Telegram Bridge

Puente bidireccional entre Microsoft Outlook y Telegram. Detecta correos entrantes en Outlook, los reenvía a Telegram, y permite responder desde Telegram manteniendo el hilo de conversación original.

```
Outlook ──► Python Bridge ──► Telegram
   ▲                            │
   └─────────── Reply ◄─────────┘
```

## Requisitos

- Windows 10/11
- Python 3.10+
- Microsoft Outlook instalado y configurado
- Cuenta de Telegram + Bot creado con @BotFather

## Instalación rápida

```bash
git clone https://github.com/maxi1103/Outlook_Telegram_Bridge.git
cd Outlook_Telegram_Bridge
pip install -r requirements.txt
```

## Configuración

### 1. Crear el bot en Telegram

1. Abre Telegram y busca **@BotFather**
2. Envía `/newbot` y sigue las instrucciones
3. Guarda el **token** que te da (ej: `123456:ABC-DEF...`)

### 2. Obtener el chat ID

- **Grupo**: Agrega [@getidsbot](https://t.me/getidsbot) al grupo y envía `/id`
- **Chat privado**: Reenvía un mensaje a [@RawDataBot](https://t.me/RawDataBot)

### 3. Crear el archivo `.env`

```bash
cp .env.example .env
```

Editar `.env` con tus datos reales:

```ini
TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklmNOPqrSTUvWXyz
TELEGRAM_TARGET_CHAT_ID=-1001234567890
```

### 4. Configurar opciones (opcional)

Editar `src/config/config.yaml`:

```yaml
outlook:
  poll_interval_seconds: 10
  mark_as_read: true
```

## Uso

```bash
python src/main.py
```

## Características

- Detección automática de correos entrantes en Outlook
- Envío del correo a Telegram con código de ticket único (`[TKT-0001]`)
- Recepción de respuestas desde Telegram y reenvío como Reply en Outlook
- Persistencia del historial en SQLite (migratable a PostgreSQL)
- Reconexión automática
- Reportes diarios de actividad

## Seguridad

Los datos sensibles (tokens, contraseñas) se almacenan en `.env`, que está en `.gitignore` y **nunca se sube a GitHub**. Usa `.env.example` como plantilla.

## Próximos pasos

- [ ] Servicio de Windows
- [ ] Interfaz web (FastAPI + React)
- [ ] Sugerencias de respuesta con IA
- [ ] Soporte multi-usuario
