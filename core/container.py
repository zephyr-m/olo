"""
Dependency Injection Container
"""
from typing import Dict, Any, TypeVar, Type, Callable
import logging

logger = logging.getLogger(__name__)

T = TypeVar('T')


class DIContainer:
    """Простой DI контейнер"""
    
    def __init__(self):
        self._services: Dict[str, Any] = {}
        self._factories: Dict[str, Callable] = {}
        self._singletons: Dict[str, Any] = {}
    
    def register_singleton(self, interface: Type[T], implementation: T) -> None:
        """Регистрация singleton сервиса"""
        key = interface.__name__
        self._singletons[key] = implementation
        logger.debug(f"Registered singleton: {key}")
    
    def register_factory(self, interface: Type[T], factory: Callable[[], T]) -> None:
        """Регистрация factory сервиса"""
        key = interface.__name__
        self._factories[key] = factory
        logger.debug(f"Registered factory: {key}")
    
    def get(self, interface: Type[T]) -> T:
        """Получение сервиса"""
        key = interface.__name__
        
        # Проверяем singleton
        if key in self._singletons:
            return self._singletons[key]
        
        # Проверяем factory
        if key in self._factories:
            return self._factories[key]()
        
        raise ValueError(f"Service {key} not registered")
    
    def has(self, interface: Type[T]) -> bool:
        """Проверка наличия сервиса"""
        key = interface.__name__
        return key in self._singletons or key in self._factories


# Глобальный контейнер
container = DIContainer()