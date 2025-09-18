"""
Централизованная обработка ошибок
"""
import logging
from typing import Dict, Any
from fastapi import HTTPException
from fastapi.responses import JSONResponse
from .exceptions import (
    MobileRAGException, DatabaseException, EmbeddingException,
    ValidationException, MCPException, ConfigurationException
)

logger = logging.getLogger(__name__)


class ErrorHandler:
    """Централизованный обработчик ошибок"""
    
    @staticmethod
    def handle_exception(e: Exception) -> JSONResponse:
        """Обработка исключений с логированием"""
        
        if isinstance(e, ValidationException):
            logger.warning(f"Validation error: {e.message}", extra={"details": e.details})
            return JSONResponse(
                status_code=400,
                content={"error": "Validation Error", "message": e.message}
            )
        
        elif isinstance(e, DatabaseException):
            logger.error(f"Database error: {e.message}", extra={"details": e.details})
            return JSONResponse(
                status_code=500,
                content={"error": "Database Error", "message": "Database operation failed"}
            )
        
        elif isinstance(e, EmbeddingException):
            logger.error(f"Embedding error: {e.message}", extra={"details": e.details})
            return JSONResponse(
                status_code=500,
                content={"error": "AI Service Error", "message": "Embedding generation failed"}
            )
        
        elif isinstance(e, MCPException):
            logger.error(f"MCP error: {e.message}", extra={"details": e.details})
            return JSONResponse(
                status_code=400,
                content={"error": "MCP Error", "message": e.message}
            )
        
        elif isinstance(e, ConfigurationException):
            logger.error(f"Configuration error: {e.message}", extra={"details": e.details})
            return JSONResponse(
                status_code=500,
                content={"error": "Configuration Error", "message": "Service configuration error"}
            )
        
        elif isinstance(e, HTTPException):
            logger.warning(f"HTTP error: {e.detail}")
            return JSONResponse(
                status_code=e.status_code,
                content={"error": "HTTP Error", "message": e.detail}
            )
        
        else:
            logger.error(f"Unexpected error: {str(e)}", exc_info=True)
            return JSONResponse(
                status_code=500,
                content={"error": "Internal Server Error", "message": "An unexpected error occurred"}
            )
    
    @staticmethod
    def log_and_raise(exception_class: type, message: str, details: Dict[str, Any] = None):
        """Логирование и выброс исключения"""
        logger.error(f"{exception_class.__name__}: {message}", extra={"details": details})
        raise exception_class(message, details)