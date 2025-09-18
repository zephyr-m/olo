"""Сервис для MCP операций с нормализацией имен коллекций"""
import logging
import re
from typing import Dict, Any
from database.connection import db_manager
from utils.helpers import normalize_collection_name, sanitize_log_input

logger = logging.getLogger(__name__)


class MCPService:
    """Сервис для MCP операций"""
    
    def __init__(self):
        self.tools = {
            "create_collection": self.create_collection,
            "create_index": self.create_index,
            "get_stats": self.get_stats,
            "clean_old_sessions": self.clean_old_sessions
        }
    
    async def execute_tool(self, tool_name: str, **params) -> Dict[str, Any]:
        """Выполнение MCP инструмента"""
        if tool_name not in self.tools:
            return {"success": False, "error": f"Неизвестный инструмент: {tool_name}"}
        
        try:
            return await self.tools[tool_name](**params)
        except Exception as e:
            logger.error(f"Ошибка выполнения {tool_name}: {sanitize_log_input(str(e))}")
            return {"success": False, "error": str(e)}
    
    async def create_collection(self, name: str) -> Dict[str, Any]:
        """Создание коллекции с нормализацией имени"""
        db = db_manager.get_database()
        if not db:
            return {"success": False, "error": "База данных недоступна"}
        
        try:
            # Нормализуем имя коллекции
            normalized_name = normalize_collection_name(name)
            
            # Проверяем, существует ли коллекция
            if db.has_collection(normalized_name):
                return {"success": False, "error": f"Коллекция '{normalized_name}' уже существует"}
            
            # Создаем коллекцию
            collection = db.create_collection(normalized_name)
            
            logger.info(f"Коллекция создана: {normalized_name} (из '{name}')")
            
            return {
                "success": True,
                "collection_name": normalized_name,
                "original_name": name,
                "normalized": name != normalized_name
            }
            
        except Exception as e:
            error_msg = f"Ошибка создания коллекции: {sanitize_log_input(str(e))}"
            logger.error(error_msg)
            return {"success": False, "error": error_msg}
    
    async def create_index(self, collection: str, fields: list) -> Dict[str, Any]:
        """Создание индекса"""
        db = db_manager.get_database()
        if not db:
            return {"success": False, "error": "База данных недоступна"}
        
        try:
            if not db.has_collection(collection):
                return {"success": False, "error": f"Коллекция '{collection}' не существует"}
            
            coll = db.collection(collection)
            index = coll.add_hash_index(fields=fields)
            
            return {"success": True, "index_id": index["id"], "fields": fields}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def get_stats(self) -> Dict[str, Any]:
        """Получение статистики БД"""
        db = db_manager.get_database()
        if not db:
            return {"success": False, "error": "База данных недоступна"}
        
        try:
            collections = db.collections()
            stats = {
                "collections_count": len(collections),
                "collections": [c["name"] for c in collections]
            }
            
            # Статистика по документам
            for coll_info in collections:
                coll_name = coll_info["name"]
                if not coll_name.startswith("_"):  # Пропускаем системные коллекции
                    try:
                        coll = db.collection(coll_name)
                        count = coll.count()
                        stats[f"{coll_name}_count"] = count
                    except:
                        pass
            
            return {"success": True, "stats": stats}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def clean_old_sessions(self, days: int = 7) -> Dict[str, Any]:
        """Очистка старых сессий"""
        db = db_manager.get_database()
        if not db:
            return {"success": False, "error": "База данных недоступна"}
        
        try:
            from datetime import datetime, timedelta
            cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
            
            query = """
            FOR session IN chat_sessions
                FILTER session.created_at < @cutoff_date
                REMOVE session IN chat_sessions
                RETURN OLD
            """
            
            cursor = db.aql.execute(query, bind_vars={"cutoff_date": cutoff_date})
            deleted_count = len(list(cursor))
            
            return {"success": True, "deleted_count": deleted_count, "days": days}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def parse_mcp_command(self, response: str) -> Dict[str, Any]:
        """Парсинг MCP команды из ответа AI"""
        mcp_match = re.search(r'MCP_CALL: (\w+)\(([^)]*)\)', response)
        if not mcp_match:
            return None
        
        tool_name = mcp_match.group(1)
        params_str = mcp_match.group(2)
        
        # Парсим параметры
        params = {}
        if params_str.strip():
            if tool_name == "create_collection":
                params = {"name": params_str.strip('"\'\'\'\"')}
            elif tool_name == "create_index":
                parts = [p.strip('"\'\'\'\"') for p in params_str.split(',')]
                if len(parts) >= 2:
                    params = {"collection": parts[0], "fields": [parts[1]]}
            elif tool_name == "clean_old_sessions":
                params = {"days": int(params_str.strip())}
        
        return {
            "tool_name": tool_name,
            "params": params,
            "match": mcp_match
        }


# Глобальный экземпляр
mcp_service = MCPService()