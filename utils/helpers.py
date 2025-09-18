"""Вспомогательные функции"""
import re
from datetime import datetime, timezone
from typing import Dict, Any
from config.settings import MODEL_PRICING, COLLECTION_NAME_MAX_LENGTH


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
    
    return name[:COLLECTION_NAME_MAX_LENGTH]


def calculate_cost(input_tokens: int, output_tokens: int, model_name: str) -> Dict[str, Any]:
    """Подсчет стоимости запроса"""
    if model_name not in MODEL_PRICING:
        return {"input_cost": 0.0, "output_cost": 0.0, "total_cost": 0.0}
    
    pricing = MODEL_PRICING[model_name]
    input_cost = (input_tokens / 1_000_000) * pricing["input"]
    output_cost = (output_tokens / 1_000_000) * pricing["output"]
    
    return {
        "input_cost": round(input_cost, 6),
        "output_cost": round(output_cost, 6),
        "total_cost": round(input_cost + output_cost, 6),
        "model_name": pricing["name"]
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