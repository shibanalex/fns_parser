from typing import Optional
from app.domain.interfaces import IProxyProvider

class StubProxyProvider(IProxyProvider):
    """Класс-заглушка для прокси. Возвращает None"""
    
    def get_proxy(self) -> Optional[str]:
        return None