import asyncio
import threading
import time
from datetime import datetime, timezone
from typing import Callable, Optional

from telegram import Update
from telegram.ext import Application, MessageHandler, filters

from src.config.settings import ConfigManager
from src.models.telegram_message import TelegramMessage
from src.telegram.utils import extract_ticket_code
from src.utils.logger import logger_service

log = logger_service.get_logger(__name__)


class TelegramBotService:
    def __init__(self):
        self._config = ConfigManager()
        self._token: Optional[str] = None
        self._app: Optional[Application] = None
        self._connected = False
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._message_callback: Optional[Callable[[TelegramMessage], None]] = None

    def load_token(self) -> bool:
        self._token = self._config.get("telegram.bot_token", "")
        if not self._token:
            self._token = self._config.get_secret("TELEGRAM_BOT_TOKEN", "")
        if not self._token:
            log.error("Telegram bot token not found. Set TELEGRAM_BOT_TOKEN in .env or config.")
            return False
        return True

    def connect(self) -> bool:
        if not self.load_token():
            return False

        try:
            self._app = Application.builder().token(self._token).build()
            self._app.add_handler(
                MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle_update)
            )
            self._running = True
            self._thread = threading.Thread(target=self._run_async, daemon=True)
            self._thread.start()
            self._connected = True
            log.info("Telegram bot started (polling)")
            return True
        except Exception as e:
            log.error(f"Failed to start Telegram bot: {e}")
            self._connected = False
            return False

    def _run_async(self):
        asyncio.set_event_loop(asyncio.new_event_loop())
        self._loop = asyncio.get_event_loop()
        self._loop.run_until_complete(self._start_polling())

    async def _start_polling(self):
        try:
            await self._app.initialize()
            await self._app.start()
            await self._app.updater.start_polling()

            while self._running:
                await asyncio.sleep(1)

        except Exception as e:
            log.error(f"Polling error: {e}")
        finally:
            try:
                await self._app.updater.stop()
                await self._app.stop()
                await self._app.shutdown()
            except Exception:
                pass

    async def _handle_update(self, update: Update, context):
        if not update.message or not update.message.text:
            return

        msg = update.message
        text = msg.text

        tg_msg = TelegramMessage(
            message_id=msg.message_id,
            chat_id=msg.chat_id,
            chat_title=msg.chat.title or msg.chat.first_name or str(msg.chat_id),
            sender_name=msg.from_user.full_name if msg.from_user else "Unknown",
            sender_id=msg.from_user.id if msg.from_user else 0,
            text=text,
            date=msg.date.replace(tzinfo=timezone.utc) if msg.date.tzinfo is None else msg.date,
            ticket_code=extract_ticket_code(text),
        )

        if self._message_callback:
            try:
                self._message_callback(tg_msg)
            except Exception as e:
                log.error(f"Message callback error: {e}")

    def send_message(self, chat_id: int, text: str, parse_mode: str = "HTML") -> bool:
        if not self._app:
            log.error("Telegram bot not connected")
            return False

        try:
            if self._loop and self._loop.is_running():
                future = asyncio.run_coroutine_threadsafe(
                    self._app.bot.send_message(
                        chat_id=chat_id, text=text, parse_mode=parse_mode
                    ),
                    self._loop,
                )
                future.result(timeout=30)
            else:
                log.error("Event loop not running")
                return False

            log.info(f"Message sent to chat {chat_id}")
            return True

        except Exception as e:
            log.error(f"Failed to send message to {chat_id}: {e}")
            return False

    def on_message(self, callback: Callable[[TelegramMessage], None]):
        self._message_callback = callback

    def is_connected(self) -> bool:
        return self._connected and self._running

    def disconnect(self):
        self._running = False
        self._connected = False
        if self._thread:
            self._thread.join(timeout=10)
        log.info("Telegram bot disconnected")

    def reconnect(self) -> bool:
        self.disconnect()
        time.sleep(2)
        return self.connect()
