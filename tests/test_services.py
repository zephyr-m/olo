"""Тесты сервисов"""
import pytest
from unittest.mock import Mock, patch
from services.embedding_service import EmbeddingService
from services.rag_service_simple import SimpleRAGService
from services.gemini_service import GeminiService


class TestEmbeddingService:
    def setup_method(self):
        self.service = EmbeddingService()

    @patch('google.generativeai.embed_content')
    def test_generate_embedding(self, mock_embed):
        mock_embed.return_value = {'embedding': [0.1, 0.2, 0.3]}
        result = self.service.generate_embedding("test text")
        assert result == [0.1, 0.2, 0.3]

    def test_cosine_similarity(self):
        vec1 = [1, 0, 0]
        vec2 = [0, 1, 0]
        similarity = self.service.cosine_similarity(vec1, vec2)
        assert similarity == 0.0

    def test_find_similar_documents(self):
        query_embedding = [1, 0, 0]
        documents = [
            {"id": "1", "title": "Doc1", "embedding": [1, 0, 0]},
            {"id": "2", "title": "Doc2", "embedding": [0, 1, 0]}
        ]
        result = self.service.find_similar_documents(query_embedding, documents, 1)
        assert len(result) == 1
        assert result[0]["id"] == "1"


class TestSimpleRAGService:
    def setup_method(self):
        self.service = SimpleRAGService()

    def test_process_mcp_command_create_collection(self):
        response = "MCP_CALL: create_collection(test)"
        result = self.service.process_mcp_command(response)
        assert "✅ Команда выполнена успешно!" in result
        assert "Коллекция" in result

    def test_process_mcp_command_no_match(self):
        response = "Обычный ответ"
        result = self.service.process_mcp_command(response)
        assert result == response

    @patch('services.gemini_service.gemini_service.is_available')
    def test_process_chat_ai_unavailable(self, mock_available):
        mock_available.return_value = False
        result = self.service.process_chat("test", "user1", "gemini-2.5-flash")
        assert "AI недоступен" in result["response"]


class TestGeminiService:
    def setup_method(self):
        self.service = GeminiService()

    @patch('google.generativeai.GenerativeModel')
    def test_generate_response_success(self, mock_model):
        mock_instance = Mock()
        mock_response = Mock()
        mock_response.text = "Test response"
        mock_response.usage_metadata.prompt_token_count = 10
        mock_response.usage_metadata.candidates_token_count = 5
        mock_instance.generate_content.return_value = mock_response
        mock_model.return_value = mock_instance

        result = self.service.generate_response("test prompt", "gemini-2.5-flash")
        assert result["success"] is True
        assert result["response"] == "Test response"

    def test_is_available(self):
        result = self.service.is_available()
        assert isinstance(result, bool)