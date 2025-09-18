"""
Тесты для модуля безопасности
"""
import pytest
from datetime import datetime, timezone
from utils.security import SecurityUtils, security


class TestSecurityUtils:
    """Тесты утилит безопасности"""
    
    def test_sanitize_html_basic(self):
        """Тест базовой санитизации HTML"""
        # XSS попытки
        malicious = "<script>alert('xss')</script>"
        result = security.sanitize_html(malicious)
        assert "&lt;script&gt;" in result
        assert "&lt;/script&gt;" in result
        assert "alert" in result
        assert "<script>" not in result
    
    def test_sanitize_html_quotes(self):
        """Тест санитизации кавычек"""
        text = 'Hello "world" & <tag>'
        result = security.sanitize_html(text)
        assert "&quot;" in result
        assert "&amp;" in result
        assert "&lt;" in result
        assert "&gt;" in result
    
    def test_sanitize_dict(self):
        """Тест санитизации словаря"""
        data = {
            "safe": "normal text",
            "malicious": "<script>alert('xss')</script>",
            "nested": {
                "inner": "<img src=x onerror=alert(1)>"
            }
        }
        
        result = security.sanitize_dict(data)
        
        assert result["safe"] == "normal text"
        assert "&lt;script&gt;" in result["malicious"]
        assert "&lt;img" in result["nested"]["inner"]
        assert "onerror" in result["nested"]["inner"]
    
    def test_sanitize_list(self):
        """Тест санитизации списка"""
        data = [
            "safe text",
            "<script>alert('xss')</script>",
            {"key": "<malicious>"}
        ]
        
        result = security.sanitize_list(data)
        
        assert result[0] == "safe text"
        assert "&lt;script&gt;" in result[1]
        assert "&lt;malicious&gt;" in result[2]["key"]
    
    def test_generate_csrf_token(self):
        """Тест генерации CSRF токена"""
        token1 = security.generate_csrf_token()
        token2 = security.generate_csrf_token()
        
        assert len(token1) > 20
        assert len(token2) > 20
        assert token1 != token2
        assert isinstance(token1, str)
        assert isinstance(token2, str)
    
    def test_validate_csrf_token(self):
        """Тест валидации CSRF токена"""
        token = security.generate_csrf_token()
        
        # Валидный токен
        assert security.validate_csrf_token(token, token) is True
        
        # Невалидный токен
        assert security.validate_csrf_token(token, "wrong") is False
        assert security.validate_csrf_token("", token) is False
        assert security.validate_csrf_token(token, "") is False
        assert security.validate_csrf_token(None, token) is False
    
    def test_hash_session_id(self):
        """Тест хеширования ID сессии"""
        session_id = "test_session_123"
        hash1 = security.hash_session_id(session_id)
        hash2 = security.hash_session_id(session_id)
        
        assert hash1 == hash2  # Детерминированность
        assert len(hash1) == 64  # SHA256 hex длина
        assert hash1 != session_id  # Хеш отличается от оригинала
    
    def test_validate_input_length(self):
        """Тест валидации длины ввода"""
        short_text = "short"
        long_text = "x" * 15000
        
        assert security.validate_input_length(short_text) is True
        assert security.validate_input_length(long_text) is False
        assert security.validate_input_length("x" * 10000) is True
        assert security.validate_input_length("x" * 10001) is False
    
    def test_get_safe_timestamp(self):
        """Тест получения безопасного timestamp"""
        timestamp = security.get_safe_timestamp()
        
        assert isinstance(timestamp, datetime)
        assert timestamp.tzinfo is not None
        assert timestamp.tzinfo == timezone.utc
    
    def test_sanitize_non_string_types(self):
        """Тест санитизации не-строковых типов"""
        # Числа
        assert security.sanitize_html(123) == "123"
        assert security.sanitize_html(45.67) == "45.67"
        
        # None
        assert security.sanitize_html(None) == "None"
        
        # Boolean
        assert security.sanitize_html(True) == "True"
        assert security.sanitize_html(False) == "False"
    
    def test_sanitize_complex_nested_structure(self):
        """Тест санитизации сложной вложенной структуры"""
        data = {
            "users": [
                {
                    "name": "<script>alert('user1')</script>",
                    "email": "user1@test.com",
                    "profile": {
                        "bio": "<img src=x onerror=alert('bio')>",
                        "tags": ["<tag1>", "safe_tag", "<script>"]
                    }
                }
            ],
            "metadata": {
                "title": "<title>Malicious</title>",
                "count": 42
            }
        }
        
        result = security.sanitize_dict(data)
        
        # Проверяем глубокую санитизацию
        user = result["users"][0]
        assert "&lt;script&gt;" in user["name"]
        assert user["email"] == "user1@test.com"  # Безопасный контент не изменился
        assert "&lt;img" in user["profile"]["bio"]
        assert "&lt;tag1&gt;" in user["profile"]["tags"][0]
        assert user["profile"]["tags"][1] == "safe_tag"
        assert "&lt;script&gt;" in user["profile"]["tags"][2]
        
        assert "&lt;title&gt;" in result["metadata"]["title"]
        assert result["metadata"]["count"] == 42  # Числа не изменились


class TestSecurityIntegration:
    """Интеграционные тесты безопасности"""
    
    def test_xss_prevention_workflow(self):
        """Тест полного workflow предотвращения XSS"""
        # Имитируем пользовательский ввод с XSS
        user_input = {
            "message": "<script>fetch('/admin/delete', {method: 'POST'})</script>",
            "title": "<img src=x onerror=fetch('/steal-data')>",
            "metadata": {
                "source": "<iframe src='javascript:alert(1)'></iframe>"
            }
        }
        
        # Санитизируем
        safe_input = security.sanitize_dict(user_input)
        
        # Проверяем, что все опасные элементы экранированы
        assert "<script>" not in str(safe_input)
        assert "<img" not in str(safe_input)
        assert "<iframe" not in str(safe_input)
        assert "javascript:" not in str(safe_input) or "blocked-javascript:" in str(safe_input)
        
        # Но содержимое сохранилось
        assert "fetch" in safe_input["message"]
        assert "onerror" in safe_input["title"]
        assert "alert" in safe_input["metadata"]["source"]
    
    def test_csrf_protection_workflow(self):
        """Тест полного workflow CSRF защиты"""
        # Генерируем токен для сессии
        session_token = security.generate_csrf_token()
        
        # Имитируем сохранение в сессии (в реальности это будет в Redis/DB)
        session_store = {"csrf_token": session_token}
        
        # Имитируем запрос с токеном
        request_token = session_token
        
        # Валидация должна пройти
        assert security.validate_csrf_token(request_token, session_store["csrf_token"])
        
        # Имитируем атаку с неправильным токеном
        malicious_token = "malicious_token"
        assert not security.validate_csrf_token(malicious_token, session_store["csrf_token"])
    
    def test_session_security_workflow(self):
        """Тест безопасности сессий"""
        # Создаем ID сессии
        session_id = "user_123_session_abc"
        
        # Хешируем для безопасного хранения
        hashed_session = security.hash_session_id(session_id)
        
        # Проверяем, что хеш стабильный
        assert security.hash_session_id(session_id) == hashed_session
        
        # Проверяем, что разные сессии дают разные хеши
        other_session = "user_456_session_def"
        assert security.hash_session_id(other_session) != hashed_session