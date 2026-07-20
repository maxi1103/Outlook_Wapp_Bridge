import signal
import sys
import time
from typing import Optional

from src.config.settings import ConfigManager
from src.database.connection import db_manager
from src.handlers.email_handler import EmailHandler
from src.handlers.message_handler import MessageHandler
from src.outlook.monitor import OutlookMonitor
from src.services.conversation_manager import ConversationManager
from src.services.report_service import ReportService
from src.services.ticket_manager import TicketManager
from src.telegram.service import TelegramBotService
from src.utils.logger import logger_service

log = logger_service.get_logger(__name__)


class BridgeApp:
    def __init__(self):
        self._config = ConfigManager()
        self._running = False
        self._outlook_monitor: Optional[OutlookMonitor] = None
        self._telegram: Optional[TelegramBotService] = None
        self._conversation_manager: Optional[ConversationManager] = None
        self._report_service: Optional[ReportService] = None
        self._email_handler: Optional[EmailHandler] = None
        self._message_handler: Optional[MessageHandler] = None
        self._target_chat_id: int = 0

    def initialize(self):
        log.info(f"Starting {self._config.get('app.name')} v{self._config.get('app.version')}")

        db_manager.init_db()
        log.info("Database initialized")

        self._target_chat_id = int(
            self._config.get("telegram.target_chat_id", 0)
            or self._config.get_secret("TELEGRAM_TARGET_CHAT_ID", "0")
        )
        if not self._target_chat_id:
            log.warning(
                "Telegram target chat ID not configured. "
                "Set 'telegram.target_chat_id' in config or TELEGRAM_TARGET_CHAT_ID in .env"
            )

        self._conversation_manager = ConversationManager()
        self._report_service = ReportService()

    def _setup_telegram(self) -> bool:
        self._telegram = TelegramBotService()
        result = self._telegram.connect()
        return result

    def _setup_outlook(self):
        self._outlook_monitor = OutlookMonitor()

    def _setup_handlers(self):
        if not self._telegram:
            raise RuntimeError("Telegram service not initialized")

        outlook_service = self._outlook_monitor.service

        self._email_handler = EmailHandler(
            telegram_service=self._telegram,
            conversation_manager=self._conversation_manager,
            outlook_service=outlook_service,
            target_chat_id=self._target_chat_id,
        )

        self._message_handler = MessageHandler(
            outlook_service=outlook_service,
            conversation_manager=self._conversation_manager,
        )

    def _register_callbacks(self):
        if self._outlook_monitor and self._email_handler:
            self._outlook_monitor.on_email_received(self._email_handler.handle)
            log.info("Outlook email callback registered")

        if self._telegram and self._message_handler:
            self._telegram.on_message(self._message_handler.handle)
            log.info("Telegram message callback registered")

    def run(self):
        try:
            self.initialize()

            log.info("Connecting to Telegram...")
            if not self._setup_telegram():
                log.error("Failed to connect to Telegram. Exiting.")
                return

            self._setup_outlook()
            self._setup_handlers()
            self._register_callbacks()

            self._outlook_monitor.start_monitoring()
            log.info("Outlook monitor started")

            self._running = True
            log.info(f"Bridge is running. Target chat: {self._target_chat_id}")

            self._main_loop()

        except KeyboardInterrupt:
            log.info("Shutdown requested")
        except Exception as e:
            log.error(f"Fatal error: {e}")
        finally:
            self.shutdown()

    def _main_loop(self):
        last_report_time = 0

        while self._running:
            try:
                if not self._telegram.is_connected():
                    log.warning("Telegram disconnected, reconnecting...")
                    self._telegram.reconnect()

                current_time = time.time()
                if current_time - last_report_time >= 86400:
                    report = self._report_service.generate_daily_summary()
                    self._report_service.log_report(report)
                    last_report_time = current_time

                time.sleep(5)

            except KeyboardInterrupt:
                break
            except Exception as e:
                log.error(f"Main loop error: {e}")
                time.sleep(10)

    def shutdown(self):
        log.info("Shutting down bridge...")
        self._running = False

        if self._outlook_monitor:
            self._outlook_monitor.stop_monitoring()

        if self._telegram:
            self._telegram.disconnect()

        db_manager.dispose()
        log.info("Bridge shutdown complete")


def main():
    bridge = BridgeApp()
    bridge.run()


if __name__ == "__main__":
    main()
