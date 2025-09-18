"""
Пул соединений для ArangoDB с автоматическим переподключением
"""
import threading
import time
from typing import Optional, Dict, Any
from queue import Queue, Empty
from arango import ArangoClient
from arango.database import StandardDatabase
from config.settings import settings
from core.logging import get_logger

logger = get_logger(__name__)


class DatabaseConnection:
    """Обертка для соединения с БД"""
    
    def __init__(self, db: StandardDatabase):
        self.db = db
        self.created_at = time.time()
        self.last_used = time.time()
        self.is_healthy = True
    
    def use(self) -> StandardDatabase:
        """Использовать соединение"""
        self.last_used = time.time()
        return self.db
    
    def is_expired(self, max_age: int = 3600) -> bool:
        """Проверка истечения срока соединения"""
        return time.time() - self.created_at > max_age
    
    def health_check(self) -> bool:
        """Проверка здоровья соединения"""
        try:
            self.db.properties()
            self.is_healthy = True
            return True
        except Exception as e:
            logger.warning(f"Connection health check failed: {e}")
            self.is_healthy = False
            return False


class ConnectionPool:
    """Пул соединений с ArangoDB"""
    
    def __init__(self, min_size: int = 2, max_size: int = 10):
        self.min_size = min_size
        self.max_size = max_size
        self.pool = Queue(maxsize=max_size)
        self.active_connections = 0
        self.lock = threading.RLock()
        self.client = None
        self._initialize_pool()
    
    def _create_client(self) -> ArangoClient:
        """Создание клиента ArangoDB"""
        # Используем правильные настройки
        arango_url = getattr(settings, 'arangodb_url', None) or getattr(settings, 'arango_url', 'http://localhost:8529')
        return ArangoClient(hosts=arango_url)
    
    def _create_connection(self) -> Optional[DatabaseConnection]:
        """Создание нового соединения"""
        try:
            if not self.client:
                self.client = self._create_client()
            
            # Используем правильные настройки
            db_name = getattr(settings, 'arangodb_database', None) or getattr(settings, 'arango_database', 'mobile_rag')
            db_user = getattr(settings, 'arangodb_username', None) or getattr(settings, 'arango_username', 'root')
            db_pass = getattr(settings, 'arangodb_password', None) or getattr(settings, 'arango_password', 'rootpassword123')
            
            db = self.client.db(
                name=db_name,
                username=db_user,
                password=db_pass
            )
            
            # Проверяем соединение
            db.properties()
            
            return DatabaseConnection(db)
            
        except Exception as e:
            logger.error(f"Failed to create database connection: {e}")
            return None
    
    def _initialize_pool(self):
        """Инициализация пула минимальными соединениями"""
        with self.lock:
            for _ in range(self.min_size):
                conn = self._create_connection()
                if conn:
                    self.pool.put(conn)
                    self.active_connections += 1
    
    def get_connection(self, timeout: int = 5) -> Optional[DatabaseConnection]:
        """Получение соединения из пула"""
        try:
            # Пытаемся получить существующее соединение
            conn = self.pool.get(timeout=timeout)
            
            # Проверяем здоровье соединения
            if not conn.health_check() or conn.is_expired():
                logger.info("Connection expired or unhealthy, creating new one")
                with self.lock:
                    self.active_connections -= 1
                
                # Создаем новое соединение
                new_conn = self._create_connection()
                if new_conn:
                    with self.lock:
                        self.active_connections += 1
                    return new_conn
                return None
            
            return conn
            
        except Empty:
            # Пул пуст, создаем новое соединение если не достигли лимита
            with self.lock:
                if self.active_connections < self.max_size:
                    conn = self._create_connection()
                    if conn:
                        self.active_connections += 1
                        return conn
            
            logger.warning("Connection pool exhausted")
            return None
    
    def return_connection(self, conn: DatabaseConnection):
        """Возврат соединения в пул"""
        if conn and conn.is_healthy:
            try:
                self.pool.put_nowait(conn)
            except:
                # Пул полон, закрываем соединение
                with self.lock:
                    self.active_connections -= 1
        else:
            with self.lock:
                self.active_connections -= 1
    
    def cleanup_expired(self):
        """Очистка истекших соединений"""
        expired_connections = []
        
        # Собираем все соединения
        while not self.pool.empty():
            try:
                conn = self.pool.get_nowait()
                if conn.is_expired() or not conn.health_check():
                    expired_connections.append(conn)
                else:
                    self.pool.put_nowait(conn)
            except Empty:
                break
        
        # Удаляем истекшие
        with self.lock:
            self.active_connections -= len(expired_connections)
        
        logger.info(f"Cleaned up {len(expired_connections)} expired connections")
    
    def get_stats(self) -> Dict[str, Any]:
        """Статистика пула соединений"""
        with self.lock:
            return {
                "active_connections": self.active_connections,
                "available_connections": self.pool.qsize(),
                "min_size": self.min_size,
                "max_size": self.max_size
            }
    
    def close_all(self):
        """Закрытие всех соединений"""
        while not self.pool.empty():
            try:
                self.pool.get_nowait()
            except Empty:
                break
        
        with self.lock:
            self.active_connections = 0


# Глобальный пул соединений
connection_pool = ConnectionPool(min_size=2, max_size=10)


class PooledDatabaseManager:
    """Менеджер БД с пулом соединений"""
    
    def __init__(self):
        self.pool = connection_pool
    
    def get_database(self) -> Optional[StandardDatabase]:
        """Получение БД из пула"""
        conn = self.pool.get_connection()
        if conn:
            return conn.use()
        return None
    
    def execute_with_retry(self, operation, max_retries: int = 3):
        """Выполнение операции с повторными попытками"""
        for attempt in range(max_retries):
            try:
                db = self.get_database()
                if not db:
                    raise Exception("No database connection available")
                
                return operation(db)
                
            except Exception as e:
                logger.warning(f"Database operation failed (attempt {attempt + 1}): {e}")
                if attempt == max_retries - 1:
                    raise
                time.sleep(0.1 * (2 ** attempt))  # Exponential backoff


# Глобальный менеджер
pooled_db_manager = PooledDatabaseManager()