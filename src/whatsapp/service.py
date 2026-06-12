from abc import ABC, abstractmethod
from typing import Callable, List, Optional

from src.models.whatsapp_message import WhatsAppMessage


class WhatsAppProvider(ABC):
    @abstractmethod
    def connect(self) -> bool:
        ...

    @abstractmethod
    def disconnect(self):
        ...

    @abstractmethod
    def is_connected(self) -> bool:
        ...

    @abstractmethod
    def send_message(self, chat_id: str, message: str) -> bool:
        ...

    @abstractmethod
    def on_message(self, callback: Callable[[WhatsAppMessage], None]):
        ...

    @abstractmethod
    def get_chat_name(self, chat_id: str) -> Optional[str]:
        ...

    @abstractmethod
    def reconnect(self) -> bool:
        ...


class WhatsAppService:
    def __init__(self, provider: WhatsAppProvider):
        self._provider = provider
        self._message_callbacks: List[Callable[[WhatsAppMessage], None]] = []

    @property
    def provider(self) -> WhatsAppProvider:
        return self._provider

    def connect(self) -> bool:
        result = self._provider.connect()
        if result:
            self._provider.on_message(self._handle_message)
        return result

    def disconnect(self):
        self._provider.disconnect()

    def is_connected(self) -> bool:
        return self._provider.is_connected()

    def send_message(self, chat_id: str, message: str) -> bool:
        return self._provider.send_message(chat_id, message)

    def on_message(self, callback: Callable[[WhatsAppMessage], None]):
        self._message_callbacks.append(callback)

    def remove_callback(self, callback: Callable):
        if callback in self._message_callbacks:
            self._message_callbacks.remove(callback)

    def _handle_message(self, message: WhatsAppMessage):
        if message.is_from_me:
            return
        for callback in self._message_callbacks:
            try:
                callback(message)
            except Exception as e:
                import logging
                logging.error(f"Message callback error: {e}")

    def reconnect(self) -> bool:
        return self._provider.reconnect()

    def get_chat_name(self, chat_id: str) -> Optional[str]:
        return self._provider.get_chat_name(chat_id)
