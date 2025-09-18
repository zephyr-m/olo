"""
Оптимизированный сервис для работы с документами
"""
from typing import List, Dict, Any, Optional
from database.connection_pool import pooled_db_manager
from database.queries import OptimizedQueries
from utils.cache import cache, cached
from core.logging import get_logger
from services.embedding_service import embedding_service

logger = get_logger(__name__)


class OptimizedDocumentService:
    """Оптимизированный сервис документов с кэшированием и пулом соединений"""
    
    def __init__(self):
        self.db_manager = pooled_db_manager
        self.queries = OptimizedQueries()
    
    @cached(ttl=300)  # Кэш на 5 минут
    def get_documents_paginated(
        self, 
        page: int = 1, 
        size: int = 20, 
        collection: Optional[str] = None
    ) -> Dict[str, Any]:
        """Получение документов с пагинацией и кэшированием"""
        def _get_documents(db):
            offset = (page - 1) * size
            
            # Используем оптимизированный запрос с bind parameters
            bind_vars = {
                'offset': offset,
                'size': size,
                'collection': collection
            }
            
            cursor = db.aql.execute(
                self.queries.get_documents_with_count(),
                bind_vars=bind_vars
            )
            
            result = list(cursor)[0]
            return result
        
        try:
            return self.db_manager.execute_with_retry(_get_documents)
        except Exception as e:
            logger.error(f"Failed to get paginated documents: {e}")
            return {
                "documents": [],
                "total": 0,
                "page": page,
                "size": size,
                "error": str(e)
            }
    
    @cached(ttl=600)  # Кэш на 10 минут
    def search_documents_fulltext(
        self, 
        search_text: str, 
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Полнотекстовый поиск с кэшированием"""
        def _search_fulltext(db):
            bind_vars = {
                'search_text': search_text,
                'limit': limit
            }
            
            cursor = db.aql.execute(
                self.queries.search_documents_fulltext(),
                bind_vars=bind_vars
            )
            
            return list(cursor)
        
        try:
            return self.db_manager.execute_with_retry(_search_fulltext)
        except Exception as e:
            logger.error(f"Fulltext search failed: {e}")
            return []
    
    @cached(ttl=1800)  # Кэш на 30 минут
    def search_documents_vector(
        self, 
        query_text: str, 
        threshold: float = 0.7,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """Векторный поиск с кэшированием эмбеддингов"""
        try:
            # Генерируем эмбеддинг для запроса (с кэшированием)
            query_embedding = embedding_service.generate_embedding(query_text)
            if not query_embedding:
                return []
            
            def _search_vector(db):
                bind_vars = {
                    'embedding': query_embedding,
                    'threshold': threshold,
                    'max_results': limit
                }
                
                cursor = db.aql.execute(
                    self.queries.search_documents_vector(),
                    bind_vars=bind_vars
                )
                
                return list(cursor)
            
            return self.db_manager.execute_with_retry(_search_vector)
            
        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            return []
    
    def create_document_optimized(
        self, 
        title: str, 
        content: str, 
        collection: str = "default"
    ) -> Dict[str, Any]:
        """Создание документа с автоматической генерацией эмбеддинга"""
        def _create_document(db):
            # Генерируем эмбеддинг
            embedding = embedding_service.generate_embedding(content)
            
            document_data = {
                'title': title,
                'content': content,
                'collection': collection,
                'embedding': embedding,
                'created_at': embedding_service.get_current_timestamp(),
                'updated_at': embedding_service.get_current_timestamp()
            }
            
            if not db.has_collection('documents'):
                db.create_collection('documents')
            
            collection_obj = db.collection('documents')
            result = collection_obj.insert(document_data)
            
            # Очищаем связанные кэши
            self._invalidate_document_caches()
            
            return {
                'success': True,
                'document_id': result['_key'],
                'has_embedding': embedding is not None
            }
        
        try:
            return self.db_manager.execute_with_retry(_create_document)
        except Exception as e:
            logger.error(f"Failed to create document: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def batch_create_documents(
        self, 
        documents: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Батчевое создание документов для лучшей производительности"""
        def _batch_create(db):
            # Генерируем эмбеддинги для всех документов
            for doc in documents:
                if 'content' in doc:
                    doc['embedding'] = embedding_service.generate_embedding(doc['content'])
                    doc['created_at'] = embedding_service.get_current_timestamp()
                    doc['updated_at'] = embedding_service.get_current_timestamp()
            
            if not db.has_collection('documents'):
                db.create_collection('documents')
            
            # Используем батчевую вставку
            bind_vars = {'documents': documents}
            cursor = db.aql.execute(
                self.queries.batch_insert_documents(),
                bind_vars=bind_vars
            )
            
            results = list(cursor)
            
            # Очищаем кэши
            self._invalidate_document_caches()
            
            return {
                'success': True,
                'created_count': len(results),
                'documents': results
            }
        
        try:
            return self.db_manager.execute_with_retry(_batch_create)
        except Exception as e:
            logger.error(f"Batch create failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    @cached(ttl=120)  # Кэш на 2 минуты
    def get_document_stats(self) -> Dict[str, Any]:
        """Получение статистики документов с кэшированием"""
        def _get_stats(db):
            stats = {}
            
            # Общее количество документов
            cursor = db.aql.execute(
                self.queries.count_documents(),
                bind_vars={'collection': None}
            )
            stats['total_documents'] = list(cursor)[0]
            
            # Количество по коллекциям
            collections_query = """
            FOR doc IN documents
            COLLECT collection = doc.collection WITH COUNT INTO count
            RETURN {collection: collection, count: count}
            """
            cursor = db.aql.execute(collections_query)
            stats['by_collection'] = list(cursor)
            
            # Последние документы
            cursor = db.aql.execute(
                self.queries.get_recent_documents(),
                bind_vars={'limit': 5}
            )
            stats['recent_documents'] = list(cursor)
            
            return stats
        
        try:
            return self.db_manager.execute_with_retry(_get_stats)
        except Exception as e:
            logger.error(f"Failed to get document stats: {e}")
            return {}
    
    def _invalidate_document_caches(self):
        """Очистка кэшей, связанных с документами"""
        # Очищаем кэши пагинации и статистики
        cache_patterns = [
            'get_documents_paginated:*',
            'get_document_stats:*',
            'search_documents_*'
        ]
        
        # Простая очистка всего кэша (в продакшене можно сделать более селективную)
        cache.clear()
        logger.info("Document caches invalidated")


# Глобальный экземпляр
optimized_document_service = OptimizedDocumentService()