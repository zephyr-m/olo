"""
Управление индексами ArangoDB для оптимизации производительности
"""
import logging
from typing import List, Dict, Any
from arango import ArangoClient
from config.settings import settings
from utils.exceptions import DatabaseException
from database.connection_pool import pooled_db_manager

logger = logging.getLogger(__name__)


class IndexManager:
    """Менеджер индексов для оптимизации запросов"""
    
    def __init__(self):
        self.db_manager = pooled_db_manager
    
    def create_performance_indexes(self) -> Dict[str, bool]:
        """Создание индексов для оптимизации производительности"""
        def _create_indexes(db):
            results = {}
            
            # Индекс для полнотекстового поиска
            results['fulltext_content'] = self._create_fulltext_index(
                db, 'documents', ['content', 'title']
            )
            
            # Индекс для временных меток
            results['timestamp_index'] = self._create_persistent_index(
                db, 'documents', ['created_at']
            )
            
            # Индекс для коллекций
            results['collection_index'] = self._create_persistent_index(
                db, 'documents', ['collection']
            )
            
            # Индекс для чат сессий
            results['chat_timestamp'] = self._create_persistent_index(
                db, 'chat_sessions', ['created_at']
            )
            
            logger.info(f"Индексы созданы: {results}")
            return results
        
        try:
            return self.db_manager.execute_with_retry(_create_indexes)
        except Exception as e:
            logger.error(f"Ошибка создания индексов: {e}")
            raise DatabaseException(f"Failed to create indexes: {e}")
    
    def _create_fulltext_index(self, db, collection: str, fields: List[str]) -> bool:
        """Создание полнотекстового индекса"""
        try:
            if not db.has_collection(collection):
                return False
            coll = db.collection(collection)
            coll.add_fulltext_index(fields=fields, min_length=2)
            return True
        except Exception as e:
            if "duplicate" not in str(e).lower():
                logger.warning(f"Fulltext index creation failed: {e}")
            return False
    
    def _create_persistent_index(self, db, collection: str, fields: List[str]) -> bool:
        """Создание persistent индекса для быстрого поиска и сортировки"""
        try:
            if not db.has_collection(collection):
                return False
            coll = db.collection(collection)
            coll.add_persistent_index(fields=fields)
            return True
        except Exception as e:
            if "duplicate" not in str(e).lower():
                logger.warning(f"Persistent index creation failed: {e}")
            return False
    
    def get_index_stats(self) -> Dict[str, Any]:
        """Получение статистики индексов"""
        def _get_stats(db):
            stats = {}
            for coll_name in ['documents', 'chat_sessions']:
                if not db.has_collection(coll_name):
                    continue
                coll = db.collection(coll_name)
                indexes = coll.indexes()
                stats[coll_name] = {
                    'count': len(indexes),
                    'types': [idx['type'] for idx in indexes],
                    'fields': [idx.get('fields', []) for idx in indexes]
                }
            return stats
        
        try:
            return self.db_manager.execute_with_retry(_get_stats)
        except Exception as e:
            logger.error(f"Failed to get index stats: {e}")
            return {}


# Глобальный экземпляр с пулом соединений
index_manager = IndexManager()