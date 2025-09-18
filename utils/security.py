"""
Модуль безопасности для санитизации пользовательского ввода
"""
import html
import re
from typing import Any, Dict, List, Union
import secrets
import hashlib
from datetime import datetime, timezone


class SecurityUtils:
    """Утилиты для обеспечения безопасности"""
    
    @staticmethod
    def sanitize_html(text: str) -> str:
        """Санитизация HTML для предотвращения XSS"""
        if not isinstance(text, str):
            return str(text)
        
        # Сначала удаляем опасные протоколы
        dangerous_protocols = ['javascript:', 'data:', 'vbscript:', 'file:', 'about:']
        sanitized = text
        for protocol in dangerous_protocols:
            sanitized = sanitized.replace(protocol, f'blocked-{protocol}')
            sanitized = sanitized.replace(protocol.upper(), f'blocked-{protocol.upper()}')
        
        # Затем экранируем HTML
        return html.escape(sanitized, quote=True)
    
    @staticmethod
    def sanitize_dict(data: Dict[str, Any]) -> Dict[str, Any]:
        """Рекурсивная санитизация словаря"""
        if not isinstance(data, dict):
            return data
            
        sanitized = {}
        for key, value in data.items():
            if isinstance(value, str):
                sanitized[key] = SecurityUtils.sanitize_html(value)
            elif isinstance(value, dict):
                sanitized[key] = SecurityUtils.sanitize_dict(value)
            elif isinstance(value, list):
                sanitized[key] = SecurityUtils.sanitize_list(value)
            else:
                sanitized[key] = value
        return sanitized
    
    @staticmethod
    def sanitize_list(data: List[Any]) -> List[Any]:
        """Санитизация списка"""
        if not isinstance(data, list):
            return data
            
        sanitized = []
        for item in data:
            if isinstance(item, str):
                sanitized.append(SecurityUtils.sanitize_html(item))
            elif isinstance(item, dict):
                sanitized.append(SecurityUtils.sanitize_dict(item))
            elif isinstance(item, list):
                sanitized.append(SecurityUtils.sanitize_list(item))
            else:
                sanitized.append(item)
        return sanitized
    
    @staticmethod
    def generate_csrf_token() -> str:
        """Генерация CSRF токена"""
        return secrets.token_urlsafe(32)
    
    @staticmethod
    def validate_csrf_token(token: str, expected: str) -> bool:
        """Валидация CSRF токена"""
        if not token or not expected:
            return False
        return secrets.compare_digest(token, expected)
    
    @staticmethod
    def hash_session_id(session_id: str) -> str:
        """Хеширование ID сессии для безопасного хранения"""
        return hashlib.sha256(session_id.encode()).hexdigest()
    
    @staticmethod
    def validate_input_length(text: str, max_length: int = 10000) -> bool:
        """Валидация длины ввода"""
        return len(text) <= max_length
    
    @staticmethod
    def get_safe_timestamp() -> datetime:
        """Получение timestamp с timezone"""
        return datetime.now(timezone.utc)


# Глобальный экземпляр для удобства
security = SecurityUtils()