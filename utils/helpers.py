"""Вспомогательные функции"""
import re
from datetime import datetime, timezone
from typing import Dict, Any
from config.settings import settings


def normalize_collection_name(name: str) -> str:
    """Нормализует имя коллекции для ArangoDB"""
    try:
        from unidecode import unidecode
        name = unidecode(name)
    except ImportError:
        pass
    
    name = re.sub(r'[^a-zA-Z0-9_]', '_', name)
    name = re.sub(r'_+', '_', name)
    name = name.strip('_')
    
    if not name or name[0].isdigit():
        name = 'collection_' + name
    
    return name[:64]  # ArangoDB limit


def calculate_cost(input_tokens: int, output_tokens: int, model_name: str) -> Dict[str, Any]:
    """Подсчет стоимости запроса (DEPRECATED - use UnifiedChatService)"""
    # Простая заглушка для обратной совместимости
    return {
        "input_cost": 0.0,
        "output_cost": 0.0,
        "total_cost": 0.0,
        "model_name": model_name
    }


def get_utc_now() -> datetime:
    """Возвращает текущее время в UTC"""
    return datetime.now(timezone.utc)


def sanitize_log_input(text: str, max_length: int = 100) -> str:
    """Санитизация входных данных для логирования"""
    if not text:
        return ""
    
    # Удаляем потенциально опасные символы
    sanitized = re.sub(r'[\r\n\t]', ' ', text)
    
    # Обрезаем длину
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length] + "..."
    
    return sanitized