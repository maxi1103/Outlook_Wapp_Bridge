import signal
import sys
import time
from typing import Optional

from src.config.settings import ConfigManager
from src.database.connection import db_manager
from src.handlers.email_handler import EmailHandler
from src.handlers.message_handler import MessageHandler
from src.outlook.monitor import OutlookMonitor
from src.repositories.conversation_repository import ConversationRepository
from src.repositories.email_repository import EmailRepository
from src.repositories.message_repository import MessageRepository
from src.repositories.ticket_repository import TicketRepository
from src.services.conversation_manager import ConversationManager
from src.services.report_service import ReportService
from src.services.ticket_manager import TicketManager
from src.utils.logger import logger_service
from src.whatsapp.service import WhatsAppService
from src.whatsapp.providers.web_provider import WhatsAppWebProvider

log = logger_service.get_logger(__name__)


class OutlookWhatsAppBridge:
    def __init__(self):
        self._config = ConfigManager()
        self._running = False
        self._outlook_monitor: Optional[OutlookMonitor] = None
        self._whatsapp_service: Optional[WhatsAppService] = None
        self._conversation_manager: Optional[ConversationManager] = None
        self._report_service: Optional[ReportService] = None
        self._email_handler: Optional[EmailHandler] = None
        self._message_handler: Optional[MessageHandler] = None
        self._target_chat_id: Optional[str] = None

    def initialize(self):
        log.info(f"Starting {self._config.get('app.name')} v{self._config.get('app.version')}")

        db_manager.init_db()
        log.info("Database initialized")

        self._target_chat_id = self._config.get("whatsapp.target_chat_id", "")
        if not self._target_chat_id:
            log.warning("WhatsApp target chat ID not configured. Set 'whatsapp.target_chat_id' in config.")

        self._conversation_manager = ConversationManager()
        self._report_service = ReportService()

    def _setup_whatsapp(self) -> bool:
        provider_type = self._config.get("whatsapp.provider", "web")

        if provider_type == "web":
            provider = WhatsAppWebProvider()
        elif provider_type == "business_api":
            from src.whatsapp.providers.business_api import WhatsAppBusinessProvider
            provider = WhatsAppBusinessProvider()
        else:
            log.error(f"Unknown WhatsApp provider: {provider_type}")
            return False

        self._whatsapp_service = WhatsAppService(provider)
        result = self._whatsapp_service.connect()
        return result

    def _setup_outlook(self):
        self._outlook_monitor = OutlookMonitor()

    def _setup_handlers(self):
        if not self._whatsapp_service:
            raise RuntimeError("WhatsApp service not initialized")

        outlook_service = self._outlook_monitor.service

        self._email_handler = EmailHandler(
            whatsapp_service=self._whatsapp_service,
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

        if self._whatsapp_service and self._message_handler:
            self._whatsapp_service.on_message(self._message_handler.handle)
            log.info("WhatsApp message callback registered")

    def run(self):
        try:
            self.initialize()

            log.info("Connecting to WhatsApp...")
            if not self._setup_whatsapp():
                log.error("Failed to connect to WhatsApp. Exiting.")
                return

            self._setup_outlook()
            self._setup_handlers()
            self._register_callbacks()

            self._outlook_monitor.start_monitoring()
            log.info("Outlook monitor started")

            self._running = True
            log.info(f"Bridge is running. Target WhatsApp: {self._target_chat_id}")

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
                if not self._whatsapp_service.is_connected():
                    log.warning("WhatsApp disconnected, reconnecting...")
                    self._whatsapp_service.reconnect()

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

        if self._whatsapp_service:
            self._whatsapp_service.disconnect()

        db_manager.dispose()
        log.info("Bridge shutdown complete")


def main():
    bridge = OutlookWhatsAppBridge()
    bridge.run()


if __name__ == "__main__":
    main()
