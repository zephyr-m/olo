"""Конфигурация приложения"""
import os
from typing import Dict, Any


class Settings:
    """Настройки приложения"""
    def __init__(self):
        # Загружаем .env файл
        from dotenv import load_dotenv
        load_dotenv()
        
        # Database
        self.arangodb_url = os.getenv('ARANGODB_URL', 'http://localhost:8529')
        self.arangodb_database = os.getenv('ARANGODB_DATABASE', 'mobile_rag')
        self.arangodb_username = os.getenv('ARANGODB_USERNAME', 'root')
        self.arangodb_password = os.getenv('ARANGODB_PASSWORD', 'rootpassword123')
        
        # Gemini
        self.gemini_api_key = os.getenv('GEMINI_API_KEY', '')
        
        # Server
        self.host = os.getenv('HOST', '0.0.0.0')
        self.port = int(os.getenv('PORT', 8000))
        
        # Chat
        self.chat_history_limit = int(os.getenv('CHAT_HISTORY_LIMIT', 15))
        self.document_search_limit = int(os.getenv('DOCUMENT_SEARCH_LIMIT', 3))
        self.cleanup_days = int(os.getenv('CLEANUP_DAYS', 7))
        
        # Отладочная информация
        print(f"🔑 Gemini API Key: {'✅ Настроен' if self.gemini_api_key and self.gemini_api_key != 'your_gemini_api_key_here' else '❌ Не настроен'}")
        print(f"🗄️ ArangoDB: {self.arangodb_url}")
        print(f"🌐 Сервер: {self.host}:{self.port}")


# Константы
MODEL_PRICING: Dict[str, Dict[str, Any]] = {
    "gemini-2.5-flash": {"input": 0.30, "output": 2.50, "name": "Gemini 2.5 Flash"},
    "gemini-2.5-pro": {"input": 1.25, "output": 10.00, "name": "Gemini 2.5 Pro"},
    "gemini-2.0-flash": {"input": 0.10, "output": 0.40, "name": "Gemini 2.0 Flash"},
    "gemini-2.0-flash-lite": {"input": 0.075, "output": 0.30, "name": "Gemini 2.0 Flash Lite"}
}

COLLECTION_NAME_MAX_LENGTH = 64

settings = Settings()