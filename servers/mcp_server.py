#!/usr/bin/env python3
"""
MCP Server для автоматического администрирования ArangoDB
Model Context Protocol - позволяет AI управлять базой данных
"""

import asyncio
import json
from typing import Dict, List, Any
from datetime import datetime, timezone
from arango import ArangoClient
from arango.exceptions import ArangoError
import os
from dotenv import load_dotenv
import logging
from utils.security import security

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MCPServer:
    def __init__(self):
        self.db = self.init_arango()
        self.authorized_users = set()  # Серверное хранение авторизованных пользователей
        self.tools = {
            "create_collection": self.create_collection,
            "create_index": self.create_index,
            "optimize_query": self.optimize_query,
            "get_stats": self.get_stats,
            "backup_data": self.backup_data,
            "clean_old_sessions": self.clean_old_sessions
        }
    
    def init_arango(self):
        try:
            client = ArangoClient(hosts=os.getenv('ARANGODB_URL', 'http://localhost:8529'))
            db = client.db(
                name=os.getenv('ARANGODB_DATABASE', 'mobile_rag'),
                username=os.getenv('ARANGODB_USERNAME', 'root'),
                password=os.getenv('ARANGODB_PASSWORD', 'rootpassword123')
            )
            db.properties()
            logger.info("MCP: ArangoDB подключение успешно")
            return db
        except Exception as e:
            logger.error(f"MCP: Ошибка подключения к ArangoDB: {e}")
            return None
    
    def normalize_collection_name(self, name: str) -> str:
        """Нормализует имя коллекции для ArangoDB"""
        import re
        
        # Используем unidecode если доступен, иначе простая транслитерация
        try:
            from unidecode import unidecode
            name = unidecode(name)
        except ImportError:
            # Простая транслитерация кириллицы
            cyrillic_map = {
                'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'yo', 'ж': 'zh',
                'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o',
                'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u', 'ф': 'f', 'х': 'h', 'ц': 'ts',
                'ч': 'ch', 'ш': 'sh', 'щ': 'sch', 'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e',
                'ю': 'yu', 'я': 'ya'
            }
            
            # Преобразуем кириллицу
            for cyr, lat in cyrillic_map.items():
                name = name.replace(cyr, lat)
                name = name.replace(cyr.upper(), lat.upper())
        
        # Оставляем только английские буквы, цифры и подчеркивания
        name = re.sub(r'[^a-zA-Z0-9_]', '_', name)
        # Убираем множественные подчеркивания
        name = re.sub(r'_+', '_', name)
        # Убираем подчеркивания в начале и конце
        name = name.strip('_')
        # Если имя пустое или начинается с цифры
        if not name or name[0].isdigit():
            name = 'collection_' + name
        return name[:64]  # ArangoDB лимит 64 символа
    
    async def create_collection(self, name: str, collection_type: str = "document") -> Dict:
        """Создание новой коллекции с нормализацией имени"""
        if not self.db:
            return {"error": "База данных недоступна"}
        
        try:
            # Нормализуем имя коллекции
            original_name = name
            normalized_name = self.normalize_collection_name(name)
            
            if collection_type == "edge":
                collection = self.db.create_collection(normalized_name, edge=True)
            else:
                collection = self.db.create_collection(normalized_name)
            
            logger.info(f"MCP: Создана коллекция {normalized_name} (из '{original_name}')")
            return {
                "success": True, 
                "collection": normalized_name, 
                "original_name": original_name,
                "normalized": original_name != normalized_name,
                "type": collection_type
            }
        except Exception as e:
            return {"error": f"Ошибка создания коллекции: {str(e)}"}
    
    async def create_index(self, collection: str, fields: List[str], index_type: str = "persistent") -> Dict:
        """Создание индекса для коллекции"""
        if not self.db:
            return {"error": "База данных недоступна"}
        
        try:
            coll = self.db.collection(collection)
            if index_type == "fulltext":
                result = coll.add_fulltext_index(fields)
            elif index_type == "geo":
                result = coll.add_geo_index(fields)
            else:
                result = coll.add_persistent_index(fields)
            
            logger.info(f"MCP: Создан {index_type} индекс для {collection} на полях {fields}")
            return {"success": True, "index_id": result["id"], "fields": fields}
        except Exception as e:
            return {"error": f"Ошибка создания индекса: {str(e)}"}
    
    async def optimize_query(self, query: str) -> Dict:
        """Анализ и оптимизация AQL запроса"""
        if not self.db:
            return {"error": "База данных недоступна"}
        
        try:
            # Объясняем план выполнения запроса
            explain = self.db.aql.explain(query)
            
            suggestions = []
            if explain.get("stats", {}).get("fullCount", 0) > 1000:
                suggestions.append("Рассмотрите добавление LIMIT для больших результатов")
            
            if "FILTER" in query and "INDEX" not in str(explain):
                suggestions.append("Добавьте индекс для полей в FILTER")
            
            return {
                "success": True,
                "execution_time": explain.get("stats", {}).get("executionTime", 0),
                "suggestions": suggestions,
                "plan": explain.get("plan", {})
            }
        except Exception as e:
            return {"error": f"Ошибка анализа запроса: {str(e)}"}
    
    async def get_stats(self) -> Dict:
        """Получение статистики базы данных"""
        if not self.db:
            return {"error": "База данных недоступна"}
        
        try:
            stats = {}
            
            # Статистика коллекций
            for collection_name in ['documents', 'chat_sessions', 'embeddings']:
                try:
                    coll = self.db.collection(collection_name)
                    count_query = f"RETURN LENGTH({collection_name})"
                    cursor = self.db.aql.execute(count_query)
                    count = list(cursor)[0]
                    stats[collection_name] = {"count": count}
                except:
                    stats[collection_name] = {"count": 0}
            
            # Общая статистика
            stats["database_info"] = self.db.properties()
            stats["timestamp"] = security.get_safe_timestamp().isoformat()
            
            return {"success": True, "stats": stats}
        except Exception as e:
            return {"error": f"Ошибка получения статистики: {str(e)}"}
    
    async def clean_old_sessions(self, days: int = 30) -> Dict:
        """Очистка старых сессий чата"""
        if not self.db:
            return {"error": "База данных недоступна"}
        
        try:
            # Удаляем сессии старше указанного количества дней
            cleanup_query = f"""
            FOR session IN chat_sessions
                FILTER DATE_DIFF(session.created_at, DATE_NOW(), 'day') > {days}
                REMOVE session IN chat_sessions
                RETURN OLD
            """
            
            cursor = self.db.aql.execute(cleanup_query)
            deleted = list(cursor)
            
            logger.info(f"MCP: Удалено {len(deleted)} старых сессий")
            return {"success": True, "deleted_count": len(deleted)}
        except Exception as e:
            return {"error": f"Ошибка очистки: {str(e)}"}
    
    async def backup_data(self, collection: str) -> Dict:
        """Создание резервной копии коллекции"""
        if not self.db:
            return {"error": "База данных недоступна"}
        
        try:
            backup_name = f"{collection}_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            # Создаем резервную коллекцию
            backup_coll = self.db.create_collection(backup_name)
            
            # Копируем данные
            copy_query = f"""
            FOR doc IN {collection}
                INSERT doc INTO {backup_name}
            """
            
            self.db.aql.execute(copy_query)
            
            logger.info(f"MCP: Создана резервная копия {backup_name}")
            return {"success": True, "backup_collection": backup_name}
        except Exception as e:
            return {"error": f"Ошибка создания резервной копии: {str(e)}"}
    
    def authorize_user(self, user_id: str, session_token: str) -> bool:
        """Авторизация пользователя на сервере"""
        # Проверяем сессию на сервере
        hashed_session = security.hash_session_id(session_token)
        user_key = f"{user_id}:{hashed_session}"
        
        # Для демо - простая проверка
        if user_id == "demo_user" and len(session_token) >= 10:
            self.authorized_users.add(user_key)
            return True
        return False
    
    async def execute_tool(self, tool_name: str, user_id: str = None, session_token: str = None, **kwargs) -> Dict:
        """Выполнение MCP инструмента с авторизацией"""
        # Проверка авторизации
        if user_id and session_token:
            if not self.authorize_user(user_id, session_token):
                return {"error": "Недостаточно прав для выполнения операции"}
        
        if tool_name not in self.tools:
            return {"error": f"Неизвестный инструмент: {tool_name}"}
        
        try:
            result = await self.tools[tool_name](**kwargs)
            
            # Логируем выполнение (санитизируем параметры)
            log_data = {
                "tool": security.sanitize_html(tool_name),
                "params": security.sanitize_dict(kwargs),
                "result": security.sanitize_dict(result) if isinstance(result, dict) else result,
                "timestamp": security.get_safe_timestamp().isoformat()
            }
            
            if self.db:
                try:
                    self.db.collection('mcp_logs').insert(log_data)
                except:
                    pass  # Не критично если логирование не удалось
            
            return result
        except Exception as e:
            return {"error": f"Ошибка выполнения {tool_name}: {str(e)}"}

# Глобальный экземпляр MCP сервера
mcp_server = MCPServer()

async def main():
    """Тестирование MCP сервера"""
    print("🔧 Тестирование MCP Server...")
    
    # Тест статистики
    stats = await mcp_server.execute_tool("get_stats")
    print(f"📊 Статистика: {json.dumps(stats, indent=2, ensure_ascii=False)}")
    
    # Тест создания индекса
    index_result = await mcp_server.execute_tool(
        "create_index", 
        collection="documents", 
        fields=["title"], 
        index_type="persistent"
    )
    print(f"🔍 Индекс: {index_result}")

if __name__ == "__main__":
    asyncio.run(main())