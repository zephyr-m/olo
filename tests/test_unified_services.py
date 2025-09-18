"""
Тесты унифицированных сервисов
"""
import pytest
from unittest.mock import Mock, patch, AsyncMock
from services.unified_mcp_service import UnifiedMCPService
from services.unified_chat_service import UnifiedChatService


class TestUnifiedMCPService:
    """Тесты унифицированного MCP сервиса"""
    
    def test_parse_mcp_command_create_collection(self):
        """Тест парсинга команды создания коллекции"""
        service = UnifiedMCPService()
        response = "MCP_CALL: create_collection(test_collection)"
        
        result = service.parse_mcp_command(response)
        
        assert result is not None
        assert result["tool_name"] == "create_collection"
        assert result["params"]["name"] == "test_collection"
    
    def test_parse_mcp_command_get_stats(self):
        """Тест парсинга команды статистики"""
        service = UnifiedMCPService()
        response = "MCP_CALL: get_stats()"
        
        result = service.parse_mcp_command(response)
        
        assert result is not None
        assert result["tool_name"] == "get_stats"
        assert result["params"] == {}
    
    def test_parse_mcp_command_invalid(self):
        """Тест парсинга невалидной команды"""
        service = UnifiedMCPService()
        response = "Обычный ответ без MCP команд"
        
        result = service.parse_mcp_command(response)
        
        assert result is None
    
    def test_normalize_collection_name(self):
        """Тест нормализации имени коллекции"""
        service = UnifiedMCPService()
        
        # Кириллица (без unidecode просто заменяется на _)
        result = service._normalize_collection_name("тестовая коллекция")
        assert "_" in result  # Проверяем что пробелы заменились
        
        # Специальные символы
        result = service._normalize_collection_name("test-collection@123")
        assert result == "test_collection_123"
        
        # Начинается с цифры
        result = service._normalize_collection_name("123test")
        assert result == "collection_123test"
    
    @pytest.mark.asyncio
    async def test_execute_tool_unknown(self):
        """Тест выполнения неизвестного инструмента"""
        service = UnifiedMCPService()
        
        result = await service.execute_tool("unknown_tool")
        
        assert result["success"] is False
        assert "Unknown tool" in result["error"]
    
    def test_format_mcp_response_success(self):
        """Тест форматирования успешного ответа"""
        service = UnifiedMCPService()
        
        original_response = "Создаю коллекцию. MCP_CALL: create_collection(test)"
        mcp_data = {
            "tool_name": "create_collection",
            "match": Mock(group=Mock(return_value="MCP_CALL: create_collection(test)"))
        }
        mcp_result = {"success": True, "collection": "test"}
        
        result = service.format_mcp_response(original_response, mcp_data, mcp_result)
        
        assert "✅ Команда выполнена успешно!" in result
        assert "Коллекция 'test' создана" in result
    
    def test_format_mcp_response_error(self):
        """Тест форматирования ошибочного ответа"""
        service = UnifiedMCPService()
        
        original_response = "MCP_CALL: create_collection(test)"
        mcp_data = {"match": Mock()}
        mcp_result = {"success": False, "error": "Collection exists"}
        
        result = service.format_mcp_response(original_response, mcp_data, mcp_result)
        
        assert "❌ Ошибка: Collection exists" in result


class TestUnifiedChatService:
    """Тесты унифицированного чат сервиса"""
    
    def test_calculate_cost(self):
        """Тест подсчета стоимости"""
        service = UnifiedChatService()
        
        result = service._calculate_cost(1000, 500, "gemini-2.5-flash")
        
        assert result["input_cost"] == 0.0003  # 1000/1M * 0.30
        assert result["output_cost"] == 0.00125  # 500/1M * 2.50
        assert result["total_cost"] == 0.00155
        assert result["model_name"] == "Gemini 2.5 Flash"
    
    def test_calculate_cost_unknown_model(self):
        """Тест подсчета стоимости для неизвестной модели"""
        service = UnifiedChatService()
        
        result = service._calculate_cost(1000, 500, "unknown-model")
        
        assert result["input_cost"] == 0
        assert result["output_cost"] == 0
        assert result["total_cost"] == 0
        assert result["model_name"] == "unknown-model"
    
    def test_build_prompt_with_docs(self):
        """Тест построения промпта с документами"""
        service = UnifiedChatService()
        
        message = "Тестовый вопрос"
        history = [{"message": "Привет", "response": "Привет!"}]
        docs = [{"title": "Тест", "content": "Тестовый контент"}]
        
        prompt = service._build_prompt(message, history, docs)
        
        assert "История разговора:" in prompt
        assert "Контекст из базы знаний:" in prompt
        assert "Тестовый вопрос" in prompt
        assert "Тестовый контент" in prompt
    
    def test_build_prompt_without_docs(self):
        """Тест построения промпта без документов"""
        service = UnifiedChatService()
        
        message = "Тестовый вопрос"
        history = []
        docs = []
        
        prompt = service._build_prompt(message, history, docs)
        
        assert "MCP инструментам:" in prompt
        assert "create_collection" in prompt
        assert "Тестовый вопрос" in prompt
    
    def test_generate_fallback_response_with_docs(self):
        """Тест fallback ответа с документами"""
        service = UnifiedChatService()
        
        docs = [
            {"title": "Тест 1", "content": "Контент 1" * 100},
            {"title": "Тест 2", "content": "Контент 2"}
        ]
        
        result = service._generate_fallback_response(docs)
        
        assert "Найдено 2 документов:" in result["response"]
        assert result["sources"] == ["Тест 1", "Тест 2"]
        assert result["tokens"] == {}
        assert result["cost"] == {}
    
    def test_generate_fallback_response_without_docs(self):
        """Тест fallback ответа без документов"""
        service = UnifiedChatService()
        
        result = service._generate_fallback_response([])
        
        assert "AI недоступен" in result["response"]
        assert result["sources"] == []
    
    @pytest.mark.asyncio
    @patch('services.unified_chat_service.db_manager')
    async def test_get_chat_history(self, mock_db_manager):
        """Тест получения истории чата"""
        service = UnifiedChatService()
        
        # Мокаем базу данных
        mock_db = Mock()
        mock_db.has_collection.return_value = True
        mock_cursor = [
            {"message": "Привет", "response": "Привет!", "created_at": "2023-01-01"},
            {"message": "Как дела?", "response": "Хорошо!", "created_at": "2023-01-02"}
        ]
        mock_db.aql.execute.return_value = mock_cursor
        mock_db_manager.get_database.return_value = mock_db
        
        result = await service._get_chat_history("user123")
        
        assert len(result) == 2
        assert result[0]["message"] == "Как дела?"  # Reversed order
        assert result[1]["message"] == "Привет"
    
    @pytest.mark.asyncio
    @patch('services.unified_chat_service.db_manager')
    async def test_get_chat_history_no_db(self, mock_db_manager):
        """Тест получения истории чата без БД"""
        service = UnifiedChatService()
        mock_db_manager.get_database.return_value = None
        
        result = await service._get_chat_history("user123")
        
        assert result == []