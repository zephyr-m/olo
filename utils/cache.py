"""
Простое кэширование в памяти для оптимизации производительности
"""
import time
import threading
import hashlib
from typing import Any, Optional, Dict, Callable
from functools import wraps
from config.settings import settings
from utils.security import security

class MemoryCache:
    """Простой кэш в памяти с TTL"""
    
    def __init__(self, default_ttl: int = 300):
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.default_ttl = default_ttl
        self._lock = threading.RLock()
    
    def get(self, key: str) -> Optional[Any]:
        """Получение значения из кэша"""
        with self._lock:
            if key not in self.cache:
                return None
            
            entry = self.cache[key]
            if time.time() > entry['expires']:
                del self.cache[key]
                return None
            
            return entry['value']
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Сохранение значения в кэш"""
        ttl = ttl or self.default_ttl
        expires = time.time() + ttl
        
        with self._lock:
            self.cache[key] = {
                'value': value,
                'expires': expires
            }
    
    def delete(self, key: str) -> None:
        """Удаление значения из кэша"""
        with self._lock:
            self.cache.pop(key, None)
    
    def clear(self) -> None:
        """Очистка всего кэша"""
        with self._lock:
            self.cache.clear()
    
    def cleanup_expired(self) -> int:
        """Очистка просроченных записей (оптимизировано)"""
        current_time = time.time()
        
        with self._lock:
            # Оптимизированная очистка за один проход
            expired_count = 0
            keys_to_delete = []
            
            for key, entry in self.cache.items():
                if current_time > entry['expires']:
                    keys_to_delete.append(key)
            
            for key in keys_to_delete:
                del self.cache[key]
                expired_count += 1
        
        return expired_count
    
    def stats(self) -> Dict[str, Any]:
        """Статистика кэша"""
        with self._lock:
            # Санитизируем ключи перед возвратом
            sanitized_keys = [security.sanitize_html(str(key)) for key in self.cache.keys()]
            return {
                'size': len(self.cache),
                'keys': sanitized_keys
            }


# Глобальный кэш
cache = MemoryCache(default_ttl=300)  # 5 минут


def cached(ttl: int = 300, key_func: Optional[Callable] = None):
    """Декоратор для кэширования результатов функций"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Генерация ключа кэша
            if key_func:
                cache_key = key_func(*args, **kwargs)
            else:
                cache_key = f"{func.__name__}:{hash(str(args) + str(sorted(kwargs.items())))}"
            
            # Попытка получить из кэша
            result = cache.get(cache_key)
            if result is not None:
                return result
            
            # Выполнение функции и кэширование результата
            result = func(*args, **kwargs)
            cache.set(cache_key, result, ttl)
            return result
        
        return wrapper
    return decorator


def cache_key_for_search(search_text: str, limit: int = None) -> str:
    """Генерация ключа кэша для поиска"""
    limit = limit or settings.max_results
    # Используем безопасное хеширование
    text_hash = hashlib.sha256(search_text.encode()).hexdigest()[:16]
    return f"search:{text_hash}:{limit}"


def cache_key_for_embedding(text: str) -> str:
    """Генерация ключа кэша для эмбеддинга"""
    text_hash = hashlib.sha256(text.encode()).hexdigest()[:16]
    return f"embedding:{text_hash}"


def cache_key_for_documents(page: int, size: int, collection: str = None) -> str:
    """Генерация ключа кэша для списка документов"""
    return f"documents:{page}:{size}:{collection or 'all'}"