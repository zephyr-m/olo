"""
Тесты конфигурации
"""
import pytest
import os
from config.settings import Settings


def test_default_settings():
    """Тест настроек по умолчанию"""
    # Создаем новые настройки без .env файла
    settings = Settings(_env_file=None)
    
    assert settings.host == "0.0.0.0"
    assert settings.port == 8003
    assert settings.debug is False
    assert settings.arango_url == "http://localhost:8529"
    assert settings.similarity_threshold == 0.3
    assert settings.max_results == 5
    assert settings.default_page_size == 20
    assert settings.http_timeout == 30


def test_env_override():
    """Тест переопределения через переменные окружения"""
    os.environ["PORT"] = "9000"
    os.environ["DEBUG"] = "true"
    os.environ["SIMILARITY_THRESHOLD"] = "0.5"
    
    settings = Settings()
    
    assert settings.port == 9000
    assert settings.debug is True
    assert settings.similarity_threshold == 0.5
    
    # Очистка
    del os.environ["PORT"]
    del os.environ["DEBUG"]
    del os.environ["SIMILARITY_THRESHOLD"]


def test_validation():
    """Тест валидации настроек"""
    settings = Settings()
    
    assert settings.max_page_size >= settings.default_page_size
    assert settings.similarity_threshold >= 0.0
    assert settings.similarity_threshold <= 1.0
    assert settings.max_results > 0