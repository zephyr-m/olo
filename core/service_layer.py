"""
Сервисный слой с dependency injection
"""
import logging
from typing import Dict, Any, List, Optional
from core.interfaces import IChatService, IMCPService, IDocumentService, IEmbeddingService, IHealthService
from core.container import container

logger = logging.getLogger(__name__)


class ServiceLayer:
    """Сервисный слой приложения"""
    
    def __init__(self):
        self._chat_service: Optional[IChatService] = None
        self._mcp_service: Optional[IMCPService] = None
        self._document_service: Optional[IDocumentService] = None
        self._embedding_service: Optional[IEmbeddingService] = None
        self._health_service: Optional[IHealthService] = None
    
    @property
    def chat_service(self) -> IChatService:
        """Получение чат сервиса"""
        if self._chat_service is None:
            self._chat_service = container.get(IChatService)
        return self._chat_service
    
    @property
    def mcp_service(self) -> IMCPService:
        """Получение MCP сервиса"""
        if self._mcp_service is None:
            self._mcp_service = container.get(IMCPService)
        return self._mcp_service
    
    @property
    def document_service(self) -> IDocumentService:
        """Получение сервиса документов"""
        if self._document_service is None:
            self._document_service = container.get(IDocumentService)
        return self._document_service
    
    @property
    def embedding_service(self) -> IEmbeddingService:
        """Получение сервиса эмбеддингов"""
        if self._embedding_service is None:
            self._embedding_service = container.get(IEmbeddingService)
        return self._embedding_service
    
    @property
    def health_service(self) -> IHealthService:
        """Получение сервиса здоровья"""
        if self._health_service is None:
            self._health_service = container.get(IHealthService)
        return self._health_service
    
    async def process_chat_request(self, message: str, user_id: str, model: str) -> Dict[str, Any]:
        """Обработка чат запроса через сервисный слой"""
        try:
            return await self.chat_service.process_chat(message, user_id, model)
        except Exception as e:
            logger.error(f"Chat processing failed: {e}")
            return {
                "response": "Извините, произошла ошибка при обработке запроса",
                "sources": [],
                "tokens": {},
                "cost": {}
            }
    
    async def execute_mcp_tool(self, tool_name: str, **params) -> Dict[str, Any]:
        """Выполнение MCP инструмента через сервисный слой"""
        try:
            return await self.mcp_service.execute_tool(tool_name, **params)
        except Exception as e:
            logger.error(f"MCP tool execution failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def create_document(self, title: str, content: str, metadata: Dict = None) -> Dict[str, Any]:
        """Создание документа через сервисный слой"""
        try:
            return await self.document_service.create_document(title, content, metadata)
        except Exception as e:
            logger.error(f"Document creation failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_documents(self, page: int, size: int, collection: str = None) -> Dict[str, Any]:
        """Получение документов через сервисный слой"""
        try:
            return await self.document_service.get_documents(page, size, collection)
        except Exception as e:
            logger.error(f"Document retrieval failed: {e}")
            return {"documents": [], "total": 0, "page": page, "size": size}
    
    def generate_embedding(self, text: str) -> List[float]:
        """Генерация эмбеддинга через сервисный слой"""
        try:
            return self.embedding_service.generate_embedding(text)
        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            return []
    
    async def check_system_health(self) -> Dict[str, Any]:
        """Проверка здоровья системы через сервисный слой"""
        try:
            return await self.health_service.check_health()
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {"status": "error", "error": str(e)}


# Глобальный экземпляр сервисного слоя
service_layer = ServiceLayer()