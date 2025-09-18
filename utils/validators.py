"""
Валидаторы данных
"""
import re
from typing import Optional
from pydantic import validator, Field
from utils.exceptions import ValidationException


def validate_text_input(text: str, min_length: int = 1, max_length: int = 10000) -> str:
    """Валидация текстового ввода"""
    if not text or not text.strip():
        raise ValidationException("Text cannot be empty")
    
    text = text.strip()
    if len(text) < min_length:
        raise ValidationException(f"Text must be at least {min_length} characters")
    
    if len(text) > max_length:
        raise ValidationException(f"Text must not exceed {max_length} characters")
    
    return text


def validate_collection_name(name: str) -> str:
    """Валидация имени коллекции"""
    if not name or not name.strip():
        raise ValidationException("Collection name cannot be empty")
    
    name = name.strip()
    if not re.match(r'^[a-zA-Z][a-zA-Z0-9_]*$', name):
        raise ValidationException("Collection name must start with letter and contain only letters, numbers, and underscores")
    
    if len(name) > 64:
        raise ValidationException("Collection name must not exceed 64 characters")
    
    return name


def validate_page_params(page: int, size: int, max_size: int = 100) -> tuple[int, int]:
    """Валидация параметров пагинации"""
    if page < 1:
        raise ValidationException("Page must be >= 1")
    
    if size < 1:
        raise ValidationException("Size must be >= 1")
    
    if size > max_size:
        raise ValidationException(f"Size must not exceed {max_size}")
    
    return page, size


def sanitize_log_input(text: str) -> str:
    """Санитизация ввода для логирования"""
    if not text:
        return ""
    
    # Удаляем потенциально опасные символы для логов
    sanitized = re.sub(r'[\r\n\t]+', ' ', str(text))
    return sanitized[:500]  # Ограничиваем длину