"""Интеграционные тесты"""
import pytest
import requests
import time
from multiprocessing import Process
import uvicorn
from main import app


class TestIntegration:
    @classmethod
    def setup_class(cls):
        """Запуск тестового сервера"""
        def run_server():
            uvicorn.run(app, host="127.0.0.1", port=8004, log_level="error")
        
        cls.server_process = Process(target=run_server)
        cls.server_process.start()
        time.sleep(3)  # Ждем запуска сервера
        cls.base_url = "http://127.0.0.1:8004"

    @classmethod
    def teardown_class(cls):
        """Остановка тестового сервера"""
        cls.server_process.terminate()
        cls.server_process.join()

    def test_full_workflow(self):
        """Тест полного workflow"""
        # 1. Проверка health
        response = requests.get(f"{self.base_url}/health")
        assert response.status_code == 200

        # 2. Создание документа
        doc_response = requests.post(f"{self.base_url}/documents", json={
            "title": "AI Test",
            "content": "Artificial Intelligence content",
            "collection": "test"
        })
        assert doc_response.status_code == 200

        # 3. Чат запрос
        chat_response = requests.post(f"{self.base_url}/chat", json={
            "message": "Расскажи об искусственном интеллекте",
            "user_id": "test_user"
        })
        assert chat_response.status_code == 200
        chat_data = chat_response.json()
        assert "response" in chat_data

        # 4. Генерация эмбеддинга
        embed_response = requests.post(f"{self.base_url}/embeddings/generate", json={
            "text": "test embedding"
        })
        assert embed_response.status_code == 200
        embed_data = embed_response.json()
        assert "embedding" in embed_data
        assert embed_data["dimension"] > 0

    def test_mcp_commands(self):
        """Тест MCP команд"""
        # Создание коллекции
        response = requests.post(f"{self.base_url}/chat", json={
            "message": "Создай коллекцию тест",
            "user_id": "test_user"
        })
        assert response.status_code == 200
        data = response.json()
        assert "Коллекция" in data["response"]

        # Добавление документа
        response = requests.post(f"{self.base_url}/chat", json={
            "message": "Добавь документ в коллекцию тест с заголовком Тест и текстом Тестовый документ",
            "user_id": "test_user"
        })
        assert response.status_code == 200
        data = response.json()
        assert "добавлен" in data["response"]

    def test_error_handling(self):
        """Тест обработки ошибок"""
        # Невалидный JSON
        response = requests.post(f"{self.base_url}/chat", 
                               data="invalid json",
                               headers={"Content-Type": "application/json"})
        assert response.status_code == 422

        # Отсутствующие поля
        response = requests.post(f"{self.base_url}/chat", json={})
        assert response.status_code == 422