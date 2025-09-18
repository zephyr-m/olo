"""
Тесты обработчика ошибок
"""
import pytest
from fastapi import HTTPException
from fastapi.responses import JSONResponse
from utils.error_handler import ErrorHandler
from utils.exceptions import (
    ValidationException, DatabaseException, EmbeddingException,
    MCPException, ConfigurationException
)


class TestErrorHandler:
    """Тесты обработчика ошибок"""
    
    def test_validation_exception(self):
        """Тест обработки ValidationException"""
        exc = ValidationException("Invalid input")
        response = ErrorHandler.handle_exception(exc)
        
        assert isinstance(response, JSONResponse)
        assert response.status_code == 400
    
    def test_database_exception(self):
        """Тест обработки DatabaseException"""
        exc = DatabaseException("DB connection failed")
        response = ErrorHandler.handle_exception(exc)
        
        assert isinstance(response, JSONResponse)
        assert response.status_code == 500
    
    def test_embedding_exception(self):
        """Тест обработки EmbeddingException"""
        exc = EmbeddingException("Embedding generation failed")
        response = ErrorHandler.handle_exception(exc)
        
        assert isinstance(response, JSONResponse)
        assert response.status_code == 500
    
    def test_mcp_exception(self):
        """Тест обработки MCPException"""
        exc = MCPException("MCP operation failed")
        response = ErrorHandler.handle_exception(exc)
        
        assert isinstance(response, JSONResponse)
        assert response.status_code == 400
    
    def test_configuration_exception(self):
        """Тест обработки ConfigurationException"""
        exc = ConfigurationException("Config error")
        response = ErrorHandler.handle_exception(exc)
        
        assert isinstance(response, JSONResponse)
        assert response.status_code == 500
    
    def test_http_exception(self):
        """Тест обработки HTTPException"""
        exc = HTTPException(status_code=404, detail="Not found")
        response = ErrorHandler.handle_exception(exc)
        
        assert isinstance(response, JSONResponse)
        assert response.status_code == 404
    
    def test_generic_exception(self):
        """Тест обработки общего исключения"""
        exc = Exception("Unexpected error")
        response = ErrorHandler.handle_exception(exc)
        
        assert isinstance(response, JSONResponse)
        assert response.status_code == 500
    
    def test_log_and_raise(self):
        """Тест логирования и выброса исключения"""
        with pytest.raises(ValidationException) as exc_info:
            ErrorHandler.log_and_raise(
                ValidationException, 
                "Test error", 
                {"detail": "test"}
            )
        
        assert str(exc_info.value) == "Test error"
        assert exc_info.value.details == {"detail": "test"}