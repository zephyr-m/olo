"""
Инициализация DI контейнера и сервисов
"""
import logging
from core.container import container
from core.interfaces import IChatService, IMCPService, IDocumentService, IEmbeddingService, IHealthService
from core.adapters import (
    ChatServiceAdapter, MCPServiceAdapter, DocumentServiceAdapter,
    EmbeddingServiceAdapter, HealthServiceAdapter
)

logger = logging.getLogger(__name__)


def bootstrap_services():
    """Инициализация всех сервисов в DI контейнере"""
    try:
        # Регистрируем адаптеры как singleton'ы
        container.register_singleton(IChatService, ChatServiceAdapter())
        container.register_singleton(IMCPService, MCPServiceAdapter())
        container.register_singleton(IDocumentService, DocumentServiceAdapter())
        container.register_singleton(IEmbeddingService, EmbeddingServiceAdapter())
        container.register_singleton(IHealthService, HealthServiceAdapter())
        
        logger.info("DI container initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to bootstrap services: {e}")
        raise


def get_service_info() -> dict:
    """Получение информации о зарегистрированных сервисах"""
    services = [
        "IChatService",
        "IMCPService", 
        "IDocumentService",
        "IEmbeddingService",
        "IHealthService"
    ]
    
    registered = {}
    for service_name in services:
        # Простая проверка через try/catch
        try:
            # Создаем временный класс для проверки
            class TempInterface:
                __name__ = service_name
            
            registered[service_name] = container.has(TempInterface)
        except:
            registered[service_name] = False
    
    return registered