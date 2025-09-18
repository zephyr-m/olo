"""
Кастомные исключения для Mobile RAG Server
"""
from typing import Optional, Dict, Any


class MobileRAGException(Exception):
    """Базовое исключение для Mobile RAG Server"""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class DatabaseException(MobileRAGException):
    """Исключения базы данных"""
    pass


class EmbeddingException(MobileRAGException):
    """Исключения генерации эмбеддингов"""
    pass


class ValidationException(MobileRAGException):
    """Исключения валидации данных"""
    pass


class MCPException(MobileRAGException):
    """Исключения MCP операций"""
    pass


class ConfigurationException(MobileRAGException):
    """Исключения конфигурации"""
    pass