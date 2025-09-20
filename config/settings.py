"""
Централизованная конфигурация для Mobile RAG Server
"""
import os
from typing import Optional, ClassVar
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from datetime import timezone


class Settings(BaseSettings):
    """Настройки приложения"""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )
    
    # Сервер
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8005)
    debug: bool = Field(default=False)
    
    # База данных ArangoDB
    arango_url: str = Field(default="http://localhost:8529")
    arango_username: str = Field(default="mobile_rag_user")
    arango_password: str = Field(default="mobile_rag_password")
    arango_database: str = Field(default="mobile_rag")
    
    # Gemini AI
    gemini_api_key: Optional[str] = Field(default=None)
    gemini_model: str = Field(default="gemini-1.5-flash")
    gemini_embedding_model: str = Field(default="text-embedding-004")
    
    # RAG настройки
    similarity_threshold: float = Field(default=0.3)
    max_results: int = Field(default=5)
    embedding_dimensions: int = Field(default=768)
    
    # Пагинация
    default_page_size: int = Field(default=20)
    max_page_size: int = Field(default=100)
    
    # Таймауты
    http_timeout: int = Field(default=30)
    db_timeout: int = Field(default=10)
    
    # Логирование
    log_level: str = Field(default="INFO")
    log_format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    # ArangoDB отключение (временно)
    disable_arangodb: bool = Field(default=True)
    
    # Timezone (не поле модели)
    timezone: ClassVar = timezone.utc


# Ценообразование моделей
MODEL_PRICING = {
    "gemini-2.5-flash": {"input": 0.30, "output": 2.50, "name": "Gemini 2.5 Flash"},
    "gemini-2.5-pro": {"input": 1.25, "output": 10.00, "name": "Gemini 2.5 Pro"},
    "gemini-2.0-flash": {"input": 0.10, "output": 0.40, "name": "Gemini 2.0 Flash"},
    "gemini-2.0-flash-lite": {"input": 0.075, "output": 0.30, "name": "Gemini 2.0 Flash Lite"}
}

# Глобальный экземпляр настроек
settings = Settings()