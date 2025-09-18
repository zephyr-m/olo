"""
Интерфейсы для сервисного слоя
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional


class IChatService(ABC):
    """Интерфейс чат сервиса"""
    
    @abstractmethod
    async def process_chat(self, message: str, user_id: str, model: str) -> Dict[str, Any]:
        pass


class IMCPService(ABC):
    """Интерфейс MCP сервиса"""
    
    @abstractmethod
    async def execute_tool(self, tool_name: str, **params) -> Dict[str, Any]:
        pass
    
    @abstractmethod
    def parse_mcp_command(self, response: str) -> Optional[Dict[str, Any]]:
        pass


class IDocumentService(ABC):
    """Интерфейс сервиса документов"""
    
    @abstractmethod
    async def create_document(self, title: str, content: str, metadata: Dict = None) -> Dict[str, Any]:
        pass
    
    @abstractmethod
    async def get_documents(self, page: int, size: int, collection: str = None) -> Dict[str, Any]:
        pass


class IEmbeddingService(ABC):
    """Интерфейс сервиса эмбеддингов"""
    
    @abstractmethod
    def generate_embedding(self, text: str) -> List[float]:
        pass
    
    @abstractmethod
    def cosine_similarity(self, emb1: List[float], emb2: List[float]) -> float:
        pass


class IHealthService(ABC):
    """Интерфейс сервиса здоровья"""
    
    @abstractmethod
    async def check_health(self) -> Dict[str, Any]:
        pass