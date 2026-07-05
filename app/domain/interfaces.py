from abc import ABC, abstractmethod
from typing import List, Optional
from .entities import PersonWithOrganizations

class IProxyProvider(ABC):
    """Порт для получения прокси."""
    
    @abstractmethod
    def get_proxy(self) -> Optional[str]:
        """Возвращает строку прокси или None, если прокси не используется."""
        pass

class IParser(ABC):
    """Порт для получения данных с сайта ФНС."""
    
    @abstractmethod
    async def fetch_data(self, search_string: str) -> List[PersonWithOrganizations]:
        """Должен вернуть до 100 директоров и до 100 их компаний."""
        pass

class IMessageBroker(ABC):
    """Порт для отправки результатов в брокеры сообщений."""
    
    @abstractmethod
    async def send_to_kafka(self, topic: str, data: dict) -> None:
        """Отправка атомарного результата (Персона-Организация) в Kafka"""
        pass

    @abstractmethod
    async def send_status_to_rmq(self, queue: str, data: dict) -> None:
        """Отправка статуса выполнения задачи обратно в RabbitMQ"""
        pass