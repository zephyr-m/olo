"""
Тесты для роутера безопасности
"""
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


class TestSecurityRouter:
    """Тесты роутера безопасности"""
    
    def test_get_csrf_token(self):
        """Тест получения CSRF токена"""
        response = client.get("/security/csrf-token")
        
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert len(data["token"]) > 20
        assert isinstance(data["token"], str)
    
    def test_csrf_token_uniqueness(self):
        """Тест уникальности CSRF токенов"""
        response1 = client.get("/security/csrf-token")
        response2 = client.get("/security/csrf-token")
        
        assert response1.status_code == 200
        assert response2.status_code == 200
        
        token1 = response1.json()["token"]
        token2 = response2.json()["token"]
        
        assert token1 != token2
    
    def test_validate_input_safe_data(self):
        """Тест валидации безопасных данных"""
        safe_data = {
            "message": "Hello world",
            "title": "Safe title",
            "metadata": {
                "author": "John Doe",
                "tags": ["safe", "clean"]
            }
        }
        
        response = client.post("/security/validate-input", json=safe_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "sanitized_data" in data
        assert data["sanitized_data"]["message"] == "Hello world"
    
    def test_validate_input_malicious_data(self):
        """Тест валидации вредоносных данных"""
        malicious_data = {
            "message": "<script>alert('xss')</script>",
            "title": "<img src=x onerror=alert(1)>",
            "metadata": {
                "author": "<iframe src='javascript:alert(1)'></iframe>",
                "tags": ["<script>", "safe"]
            }
        }
        
        response = client.post("/security/validate-input", json=malicious_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        
        sanitized = data["sanitized_data"]
        
        # Проверяем, что опасные теги экранированы
        assert "&lt;script&gt;" in sanitized["message"]
        assert "&lt;img" in sanitized["title"]
        assert "&lt;iframe" in sanitized["metadata"]["author"]
        assert "&lt;script&gt;" in sanitized["metadata"]["tags"][0]
        
        # Безопасные данные не изменились
        assert sanitized["metadata"]["tags"][1] == "safe"
    
    def test_validate_input_large_data(self):
        """Тест валидации слишком больших данных"""
        large_data = {
            "message": "x" * 60000  # Превышает лимит в 50000
        }
        
        response = client.post("/security/validate-input", json=large_data)
        
        assert response.status_code == 413
        assert "слишком большие" in response.json()["detail"].lower()
    
    def test_get_security_headers(self):
        """Тест получения заголовков безопасности"""
        response = client.get("/security/security-headers")
        
        assert response.status_code == 200
        headers = response.json()
        
        # Проверяем наличие основных заголовков безопасности
        assert "X-Content-Type-Options" in headers
        assert "X-Frame-Options" in headers
        assert "X-XSS-Protection" in headers
        assert "Strict-Transport-Security" in headers
        assert "Content-Security-Policy" in headers
        assert "Referrer-Policy" in headers
        
        # Проверяем значения
        assert headers["X-Content-Type-Options"] == "nosniff"
        assert headers["X-Frame-Options"] == "DENY"
        assert "max-age" in headers["Strict-Transport-Security"]
    
    def test_report_security_issue(self):
        """Тест отправки отчета о проблеме безопасности"""
        security_report = {
            "type": "xss",
            "description": "Found XSS vulnerability in search field",
            "url": "/search?q=<script>alert(1)</script>",
            "severity": "high"
        }
        
        response = client.post("/security/report-security-issue", json=security_report)
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "received"
        assert "получен" in data["message"]
    
    def test_report_security_issue_with_malicious_content(self):
        """Тест отправки отчета с вредоносным содержимым"""
        malicious_report = {
            "type": "<script>alert('xss')</script>",
            "description": "<img src=x onerror=fetch('/admin/delete')>",
            "payload": {
                "nested": "<iframe src='javascript:alert(1)'></iframe>"
            }
        }
        
        response = client.post("/security/report-security-issue", json=malicious_report)
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "received"
        
        # Проверяем, что вредоносное содержимое было санитизировано в логах
        # (это проверяется через логирование, здесь просто убеждаемся что запрос прошел)
    
    def test_validate_input_nested_structures(self):
        """Тест валидации сложных вложенных структур"""
        complex_data = {
            "users": [
                {
                    "name": "<script>alert('user1')</script>",
                    "email": "user1@test.com",
                    "profile": {
                        "bio": "<img src=x onerror=alert('bio')>",
                        "tags": ["<tag1>", "safe_tag"]
                    }
                },
                {
                    "name": "Safe User",
                    "email": "user2@test.com"
                }
            ],
            "metadata": {
                "title": "<title>Malicious</title>",
                "count": 42
            }
        }
        
        response = client.post("/security/validate-input", json=complex_data)
        
        assert response.status_code == 200
        data = response.json()
        sanitized = data["sanitized_data"]
        
        # Проверяем глубокую санитизацию
        user1 = sanitized["users"][0]
        assert "&lt;script&gt;" in user1["name"]
        assert user1["email"] == "user1@test.com"  # Безопасный контент не изменился
        assert "&lt;img" in user1["profile"]["bio"]
        assert "&lt;tag1&gt;" in user1["profile"]["tags"][0]
        assert user1["profile"]["tags"][1] == "safe_tag"
        
        # Второй пользователь остался без изменений
        user2 = sanitized["users"][1]
        assert user2["name"] == "Safe User"
        assert user2["email"] == "user2@test.com"
        
        # Метаданные
        assert "&lt;title&gt;" in sanitized["metadata"]["title"]
        assert sanitized["metadata"]["count"] == 42  # Числа не изменились


class TestSecurityIntegration:
    """Интеграционные тесты безопасности"""
    
    def test_csrf_protection_workflow(self):
        """Тест полного workflow CSRF защиты"""
        # Получаем CSRF токен
        token_response = client.get("/security/csrf-token")
        assert token_response.status_code == 200
        csrf_token = token_response.json()["token"]
        
        # В реальном приложении этот токен использовался бы в формах
        # Здесь просто проверяем, что токен валидный
        assert len(csrf_token) > 20
        assert isinstance(csrf_token, str)
    
    def test_input_sanitization_workflow(self):
        """Тест полного workflow санитизации ввода"""
        # Имитируем пользовательский ввод с различными типами XSS
        user_input = {
            "search_query": "<script>fetch('/admin/users').then(r=>r.json()).then(console.log)</script>",
            "comment": "<img src=x onerror=\"fetch('/api/delete-all', {method: 'POST'})\">",
            "profile": {
                "bio": "<iframe src='data:text/html,<script>alert(document.cookie)</script>'></iframe>",
                "website": "javascript:alert('xss')"
            }
        }
        
        # Санитизируем через API
        response = client.post("/security/validate-input", json=user_input)
        assert response.status_code == 200
        
        sanitized = response.json()["sanitized_data"]
        
        # Проверяем, что все опасные элементы экранированы
        assert "<script>" not in str(sanitized)
        assert "<img" not in str(sanitized)
        assert "<iframe" not in str(sanitized)
        assert "javascript:" not in str(sanitized) or "blocked-javascript:" in str(sanitized)
        
        # Но содержимое сохранилось в безопасном виде
        assert "fetch" in sanitized["search_query"]
        assert "onerror" in sanitized["comment"]
        assert "alert" in sanitized["profile"]["bio"]