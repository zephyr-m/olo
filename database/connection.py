"""Подключение к ArangoDB"""
import logging
from typing import Optional
from arango import ArangoClient
from arango.database import StandardDatabase
from arango.exceptions import ArangoError
from config.settings import settings

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Менеджер подключения к ArangoDB"""
    
    def __init__(self):
        self._db: Optional[StandardDatabase] = None
        self._client: Optional[ArangoClient] = None
    
    def connect(self) -> Optional[StandardDatabase]:
        """Подключение к базе данных"""
        # Проверяем флаг отключения ArangoDB
        if settings.disable_arangodb:
            logger.info("ArangoDB отключена в настройках (disable_arangodb=True)")
            return None
            
        if self._db:
            return self._db
            
        try:
            self._client = ArangoClient(hosts=settings.arangodb_url)
            self._db = self._client.db(
                name=settings.arangodb_database,
                username=settings.arangodb_username,
                password=settings.arangodb_password
            )
            
            # Проверяем подключение
            self._db.properties()
            logger.info("ArangoDB подключение успешно")
            return self._db
            
        except ArangoError as e:
            logger.error(f"Ошибка подключения к ArangoDB: {e}")
            return None
        except Exception as e:
            logger.error(f"Неожиданная ошибка при подключении к ArangoDB: {e}")
            return None
    
    def get_database(self) -> Optional[StandardDatabase]:
        """Получить подключение к БД"""
        if settings.disable_arangodb:
            return None
        return self._db or self.connect()
    
    def is_healthy(self) -> bool:
        """Проверка состояния подключения"""
        if settings.disable_arangodb:
            return False
        if not self._db:
            return False
        
        try:
            self._db.collections()
            return True
        except Exception:
            return False
    
    def disconnect(self):
        """Закрытие подключения"""
        if self._client:
            self._client.close()
        self._db = None
        self._client = None


# Глобальный экземпляр
db_manager = DatabaseManager()