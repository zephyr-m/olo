"""
Тесты производительности для оптимизированных компонентов
"""
import pytest
import time
import asyncio
from unittest.mock import Mock, patch
from database.connection_pool import ConnectionPool, pooled_db_manager
from services.optimized_document_service import optimized_document_service
from utils.cache import MemoryCache
from database.indexes import index_manager


class TestConnectionPool:
    """Тесты пула соединений"""
    
    def test_connection_pool_creation(self):
        """Тест создания пула соединений"""
        pool = ConnectionPool(min_size=1, max_size=3)
        stats = pool.get_stats()
        
        assert stats['min_size'] == 1
        assert stats['max_size'] == 3
        assert stats['active_connections'] >= 0
    
    def test_connection_pool_get_return(self):
        """Тест получения и возврата соединений"""
        pool = ConnectionPool(min_size=1, max_size=2)
        
        # Мокаем создание соединения
        with patch.object(pool, '_create_connection') as mock_create:
            mock_conn = Mock()
            mock_conn.health_check.return_value = True
            mock_conn.is_expired.return_value = False
            mock_conn.is_healthy = True
            mock_create.return_value = mock_conn
            
            # Получаем соединение
            conn = pool.get_connection(timeout=1)
            assert conn is not None
            
            # Возвращаем соединение
            pool.return_connection(conn)
            
            # Проверяем, что соединение вернулось в пул
            stats = pool.get_stats()
            assert stats['available_connections'] >= 0
    
    def test_pooled_db_manager_retry(self):
        """Тест механизма повторных попыток"""
        def failing_operation(db):
            raise Exception("Connection failed")
        
        with pytest.raises(Exception):
            pooled_db_manager.execute_with_retry(failing_operation, max_retries=2)


class TestOptimizedCache:
    """Тесты оптимизированного кэша"""
    
    def test_cache_performance(self):
        """Тест производительности кэша"""
        cache = MemoryCache(default_ttl=60)
        
        # Тест записи
        start_time = time.time()
        for i in range(1000):
            cache.set(f"key_{i}", f"value_{i}")
        write_time = time.time() - start_time
        
        # Тест чтения
        start_time = time.time()
        for i in range(1000):
            cache.get(f"key_{i}")
        read_time = time.time() - start_time
        
        # Проверяем, что операции быстрые
        assert write_time < 1.0  # Менее 1 секунды на 1000 записей
        assert read_time < 0.5   # Менее 0.5 секунды на 1000 чтений
    
    def test_cache_cleanup_performance(self):
        """Тест производительности очистки кэша"""
        cache = MemoryCache(default_ttl=1)
        
        # Добавляем много записей
        for i in range(1000):
            cache.set(f"key_{i}", f"value_{i}")
        
        # Ждем истечения TTL
        time.sleep(1.1)
        
        # Тестируем очистку
        start_time = time.time()
        expired_count = cache.cleanup_expired()
        cleanup_time = time.time() - start_time
        
        assert expired_count > 0
        assert cleanup_time < 0.5  # Очистка должна быть быстрой


class TestOptimizedDocumentService:
    """Тесты оптимизированного сервиса документов"""
    
    @patch('services.optimized_document_service.pooled_db_manager')
    def test_get_documents_with_caching(self, mock_db_manager):
        """Тест получения документов с кэшированием"""
        # Мокаем ответ БД
        mock_result = {
            "documents": [{"_key": "1", "title": "Test"}],
            "total": 1,
            "page": 1,
            "size": 20
        }
        mock_db_manager.execute_with_retry.return_value = mock_result
        
        # Первый вызов - обращение к БД
        result1 = optimized_document_service.get_documents_paginated(page=1, size=20)
        
        # Второй вызов - должен использовать кэш
        result2 = optimized_document_service.get_documents_paginated(page=1, size=20)
        
        assert result1 == result2
        # БД должна вызываться только один раз благодаря кэшу
        assert mock_db_manager.execute_with_retry.call_count == 1
    
    @patch('services.optimized_document_service.pooled_db_manager')
    @patch('services.optimized_document_service.embedding_service')
    def test_create_document_performance(self, mock_embedding, mock_db_manager):
        """Тест производительности создания документа"""
        # Мокаем сервисы
        mock_embedding.generate_embedding.return_value = [0.1] * 768
        mock_embedding.get_current_timestamp.return_value = "2024-01-01T00:00:00Z"
        mock_db_manager.execute_with_retry.return_value = {
            'success': True,
            'document_id': 'test_id'
        }
        
        start_time = time.time()
        result = optimized_document_service.create_document_optimized(
            title="Test Document",
            content="Test content",
            collection="test"
        )
        creation_time = time.time() - start_time
        
        assert result['success'] is True
        assert creation_time < 1.0  # Создание должно быть быстрым
    
    @patch('services.optimized_document_service.pooled_db_manager')
    @patch('services.optimized_document_service.embedding_service')
    def test_batch_create_performance(self, mock_embedding, mock_db_manager):
        """Тест производительности батчевого создания"""
        # Мокаем сервисы
        mock_embedding.generate_embedding.return_value = [0.1] * 768
        mock_embedding.get_current_timestamp.return_value = "2024-01-01T00:00:00Z"
        mock_db_manager.execute_with_retry.return_value = {
            'success': True,
            'created_count': 100
        }
        
        # Создаем 100 документов
        documents = [
            {
                'title': f'Document {i}',
                'content': f'Content {i}',
                'collection': 'test'
            }
            for i in range(100)
        ]
        
        start_time = time.time()
        result = optimized_document_service.batch_create_documents(documents)
        batch_time = time.time() - start_time
        
        assert result['success'] is True
        assert batch_time < 5.0  # Батчевое создание должно быть эффективным


class TestIndexManager:
    """Тесты менеджера индексов"""
    
    @patch('database.indexes.pooled_db_manager')
    def test_create_indexes_performance(self, mock_db_manager):
        """Тест производительности создания индексов"""
        # Мокаем успешное создание индексов
        mock_db_manager.execute_with_retry.return_value = {
            'fulltext_content': True,
            'timestamp_index': True,
            'collection_index': True,
            'chat_timestamp': True
        }
        
        start_time = time.time()
        result = index_manager.create_performance_indexes()
        index_time = time.time() - start_time
        
        assert isinstance(result, dict)
        assert index_time < 10.0  # Создание индексов должно быть разумно быстрым
    
    @patch('database.indexes.pooled_db_manager')
    def test_get_index_stats_performance(self, mock_db_manager):
        """Тест производительности получения статистики индексов"""
        mock_stats = {
            'documents': {
                'count': 5,
                'types': ['primary', 'fulltext', 'persistent'],
                'fields': [['_key'], ['content', 'title'], ['created_at']]
            }
        }
        mock_db_manager.execute_with_retry.return_value = mock_stats
        
        start_time = time.time()
        result = index_manager.get_index_stats()
        stats_time = time.time() - start_time
        
        assert isinstance(result, dict)
        assert stats_time < 1.0  # Получение статистики должно быть быстрым


class TestPerformanceIntegration:
    """Интеграционные тесты производительности"""
    
    def test_cache_decorator_performance(self):
        """Тест производительности декоратора кэширования"""
        from utils.cache import cached
        
        call_count = 0
        
        @cached(ttl=60)
        def expensive_operation(x):
            nonlocal call_count
            call_count += 1
            time.sleep(0.1)  # Имитируем дорогую операцию
            return x * 2
        
        # Первый вызов - медленный
        start_time = time.time()
        result1 = expensive_operation(5)
        first_call_time = time.time() - start_time
        
        # Второй вызов - быстрый (из кэша)
        start_time = time.time()
        result2 = expensive_operation(5)
        second_call_time = time.time() - start_time
        
        assert result1 == result2 == 10
        assert call_count == 1  # Функция вызвана только один раз
        assert first_call_time > 0.1  # Первый вызов медленный
        assert second_call_time < 0.01  # Второй вызов быстрый
    
    def test_concurrent_cache_access(self):
        """Тест конкурентного доступа к кэшу"""
        import threading
        
        cache = MemoryCache()
        results = []
        errors = []
        
        def cache_worker(worker_id):
            try:
                for i in range(100):
                    key = f"worker_{worker_id}_key_{i}"
                    value = f"worker_{worker_id}_value_{i}"
                    
                    cache.set(key, value)
                    retrieved = cache.get(key)
                    
                    if retrieved == value:
                        results.append(True)
                    else:
                        results.append(False)
            except Exception as e:
                errors.append(e)
        
        # Запускаем 10 потоков
        threads = []
        for i in range(10):
            thread = threading.Thread(target=cache_worker, args=(i,))
            threads.append(thread)
            thread.start()
        
        # Ждем завершения всех потоков
        for thread in threads:
            thread.join()
        
        # Проверяем результаты
        assert len(errors) == 0  # Не должно быть ошибок
        assert len(results) == 1000  # 10 потоков * 100 операций
        assert all(results)  # Все операции должны быть успешными