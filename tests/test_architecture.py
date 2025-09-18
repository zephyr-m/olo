"""
Тесты архитектурных улучшений
"""
import pytest
from unittest.mock import Mock, AsyncMock
from core.container import DIContainer
from core.service_layer import ServiceLayer
from core.interfaces import IChatService, IMCPService
from core.adapters import ChatServiceAdapter, MCPServiceAdapter
from core.bootstrap import bootstrap_services, get_service_info


class TestDIContainer:
    """Тесты DI контейнера"""
    
    def test_register_and_get_singleton(self):
        """Тест регистрации и получения singleton"""
        container = DIContainer()
        
        class TestService:
            def test_method(self):
                return "test"
        
        service_instance = TestService()
        container.register_singleton(TestService, service_instance)
        
        retrieved = container.get(TestService)
        assert retrieved is service_instance
        assert retrieved.test_method() == "test"
    
    def test_register_and_get_factory(self):
        """Тест регистрации и получения factory"""
        container = DIContainer()
        
        class TestService:
            def __init__(self, value):
                self.value = value
        
        def factory():
            return TestService("factory_value")
        
        container.register_factory(TestService, factory)
        
        retrieved = container.get(TestService)
        assert isinstance(retrieved, TestService)
        assert retrieved.value == "factory_value"
    
    def test_has_service(self):
        """Тест проверки наличия сервиса"""
        container = DIContainer()
        
        class TestService:
            pass
        
        assert not container.has(TestService)
        
        container.register_singleton(TestService, TestService())
        assert container.has(TestService)
    
    def test_get_unregistered_service(self):
        """Тест получения незарегистрированного сервиса"""
        container = DIContainer()
        
        class UnregisteredService:
            pass
        
        with pytest.raises(ValueError, match="Service UnregisteredService not registered"):
            container.get(UnregisteredService)


class TestServiceLayer:
    """Тесты сервисного слоя"""
    
    def test_service_layer_initialization(self):
        """Тест инициализации сервисного слоя"""
        service_layer = ServiceLayer()
        
        # Проверяем, что все сервисы изначально None
        assert service_layer._chat_service is None
        assert service_layer._mcp_service is None
    
    @pytest.mark.asyncio
    async def test_process_chat_request(self):
        """Тест обработки чат запроса"""
        # Мокаем чат сервис
        mock_chat_service = AsyncMock(spec=IChatService)
        mock_chat_service.process_chat.return_value = {
            "response": "Test response",
            "sources": [],
            "tokens": {},
            "cost": {}
        }
        
        service_layer = ServiceLayer()
        service_layer._chat_service = mock_chat_service
        
        result = await service_layer.process_chat_request("test message", "user123", "gemini-2.5-flash")
        
        assert result["response"] == "Test response"
        mock_chat_service.process_chat.assert_called_once_with("test message", "user123", "gemini-2.5-flash")
    
    @pytest.mark.asyncio
    async def test_process_chat_request_error(self):
        """Тест обработки ошибки в чат запросе"""
        # Мокаем чат сервис с ошибкой
        mock_chat_service = AsyncMock(spec=IChatService)
        mock_chat_service.process_chat.side_effect = Exception("Test error")
        
        service_layer = ServiceLayer()
        service_layer._chat_service = mock_chat_service
        
        result = await service_layer.process_chat_request("test message", "user123", "gemini-2.5-flash")
        
        assert "ошибка при обработке запроса" in result["response"]
        assert result["sources"] == []
    
    @pytest.mark.asyncio
    async def test_execute_mcp_tool(self):
        """Тест выполнения MCP инструмента"""
        # Мокаем MCP сервис
        mock_mcp_service = AsyncMock(spec=IMCPService)
        mock_mcp_service.execute_tool.return_value = {"success": True, "result": "test"}
        
        service_layer = ServiceLayer()
        service_layer._mcp_service = mock_mcp_service
        
        result = await service_layer.execute_mcp_tool("test_tool", param1="value1")
        
        assert result["success"] is True
        assert result["result"] == "test"
        mock_mcp_service.execute_tool.assert_called_once_with("test_tool", param1="value1")


class TestAdapters:
    """Тесты адаптеров"""
    
    @pytest.mark.asyncio
    async def test_chat_service_adapter(self):
        """Тест адаптера чат сервиса"""
        adapter = ChatServiceAdapter()
        
        # Проверяем, что адаптер реализует интерфейс
        assert isinstance(adapter, IChatService)
        
        # Тест будет работать только если unified_chat_service доступен
        # В реальном тесте нужно мокать зависимости
    
    @pytest.mark.asyncio
    async def test_mcp_service_adapter(self):
        """Тест адаптера MCP сервиса"""
        adapter = MCPServiceAdapter()
        
        # Проверяем, что адаптер реализует интерфейс
        assert isinstance(adapter, IMCPService)
        
        # Тест парсинга команд
        result = adapter.parse_mcp_command("MCP_CALL: test_command()")
        # Результат зависит от реализации unified_mcp_service


class TestBootstrap:
    """Тесты инициализации"""
    
    def test_get_service_info(self):
        """Тест получения информации о сервисах"""
        info = get_service_info()
        
        assert isinstance(info, dict)
        assert "IChatService" in info
        assert "IMCPService" in info
        assert "IDocumentService" in info
        assert "IEmbeddingService" in info
        assert "IHealthService" in info
        
        # Все значения должны быть boolean
        for service_name, registered in info.items():
            assert isinstance(registered, bool)