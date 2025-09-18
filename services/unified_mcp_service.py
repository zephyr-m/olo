"""
Унифицированный MCP сервис для устранения дублирования
"""
import re
import logging
from typing import Dict, Any, Optional, Tuple
from utils.validators import sanitize_log_input
from utils.exceptions import MCPException
from config.settings import settings

logger = logging.getLogger(__name__)


class UnifiedMCPService:
    """Унифицированный сервис для обработки MCP команд"""
    
    def __init__(self):
        self.tools = {
            'create_collection': self._create_collection,
            'create_index': self._create_index,
            'get_stats': self._get_stats,
            'clean_old_sessions': self._clean_old_sessions,
            'web_search': self._web_search
        }
    
    def parse_mcp_command(self, response: str) -> Optional[Dict[str, Any]]:
        """Парсинг MCP команды из ответа AI"""
        mcp_match = re.search(r'MCP_CALL:\s*(\w+)\(([^)]*)\)', response)
        if not mcp_match:
            return None
        
        tool_name = mcp_match.group(1)
        params_str = mcp_match.group(2)
        
        if tool_name not in self.tools:
            return None
        
        params = self._parse_parameters(tool_name, params_str)
        
        return {
            'tool_name': tool_name,
            'params': params,
            'match': mcp_match
        }
    
    def _parse_parameters(self, tool_name: str, params_str: str) -> Dict[str, Any]:
        """Парсинг параметров для разных инструментов"""
        params = {}
        
        if not params_str.strip():
            return params
        
        try:
            if tool_name == "create_collection":
                raw_name = params_str.strip('"\'')
                params = {"name": self._normalize_collection_name(raw_name)}
            
            elif tool_name == "create_index":
                parts = [p.strip('"\'') for p in params_str.split(',')]
                if len(parts) >= 2:
                    params = {"collection": parts[0], "fields": [parts[1]]}
            
            elif tool_name == "clean_old_sessions":
                params = {"days": int(params_str.strip())}
            
            elif tool_name == "web_search":
                params = {"query": params_str.strip('"\'')[:200]}  # Ограничиваем длину
            
            elif tool_name == "get_stats":
                pass  # Нет параметров
                
        except (ValueError, IndexError) as e:
            logger.warning(f"Ошибка парсинга параметров для {tool_name}: {e}")
            
        return params
    
    def _normalize_collection_name(self, name: str) -> str:
        """Нормализация имени коллекции"""
        try:
            from unidecode import unidecode
            name = unidecode(name)
        except ImportError:
            pass
        
        name = re.sub(r'[^a-zA-Z0-9_]', '_', name)
        name = re.sub(r'_+', '_', name).strip('_')
        
        if not name or name[0].isdigit():
            name = 'collection_' + name
            
        return name[:64]
    
    async def execute_tool(self, tool_name: str, **params) -> Dict[str, Any]:
        """Выполнение MCP инструмента"""
        if tool_name not in self.tools:
            return {"success": False, "error": f"Unknown tool: {tool_name}"}
        
        try:
            return await self.tools[tool_name](**params)
        except Exception as e:
            logger.error(f"MCP tool {tool_name} error: {sanitize_log_input(str(e))}")
            return {"success": False, "error": str(e)}
    
    async def _create_collection(self, name: str) -> Dict[str, Any]:
        """Создание коллекции"""
        try:
            from database.connection import db_manager
            db = db_manager.get_database()
            
            if not db:
                return {"success": False, "error": "Database not available"}
            
            if db.has_collection(name):
                return {"success": True, "collection": name, "message": "Collection already exists"}
            
            db.create_collection(name)
            return {"success": True, "collection": name, "message": "Collection created"}
            
        except Exception as e:
            return {"success": False, "error": f"Failed to create collection: {e}"}
    
    async def _create_index(self, collection: str, fields: list) -> Dict[str, Any]:
        """Создание индекса"""
        try:
            from database.connection import db_manager
            db = db_manager.get_database()
            
            if not db or not db.has_collection(collection):
                return {"success": False, "error": "Collection not found"}
            
            coll = db.collection(collection)
            coll.add_hash_index(fields=fields)
            
            return {"success": True, "collection": collection, "fields": fields}
            
        except Exception as e:
            return {"success": False, "error": f"Failed to create index: {e}"}
    
    async def _get_stats(self) -> Dict[str, Any]:
        """Получение статистики"""
        try:
            from database.connection import db_manager
            db = db_manager.get_database()
            
            if not db:
                return {"success": False, "error": "Database not available"}
            
            collections = db.collections()
            stats = {}
            
            for coll_info in collections:
                if not coll_info['system']:
                    coll = db.collection(coll_info['name'])
                    stats[coll_info['name']] = coll.count()
            
            return {"success": True, "stats": stats}
            
        except Exception as e:
            return {"success": False, "error": f"Failed to get stats: {e}"}
    
    async def _clean_old_sessions(self, days: int = 7) -> Dict[str, Any]:
        """Очистка старых сессий"""
        try:
            from database.connection import db_manager
            from datetime import datetime, timedelta
            
            db = db_manager.get_database()
            if not db or not db.has_collection('chat_sessions'):
                return {"success": False, "error": "Chat sessions collection not found"}
            
            cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
            
            query = """
            FOR session IN chat_sessions
                FILTER session.created_at < @cutoff_date
                REMOVE session IN chat_sessions
                RETURN OLD
            """
            
            cursor = db.aql.execute(query, bind_vars={'cutoff_date': cutoff_date})
            deleted_count = len(list(cursor))
            
            return {"success": True, "deleted_count": deleted_count, "days": days}
            
        except Exception as e:
            return {"success": False, "error": f"Failed to clean sessions: {e}"}
    
    async def _web_search(self, query: str) -> Dict[str, Any]:
        """Веб-поиск (заглушка)"""
        # Простая заглушка для веб-поиска
        return {
            "success": True, 
            "query": query,
            "results": [],
            "message": "Web search not implemented"
        }
    
    def format_mcp_response(self, original_response: str, mcp_data: Dict, mcp_result: Dict) -> str:
        """Форматирование ответа с результатом MCP"""
        if not mcp_result.get("success"):
            return f"❌ Ошибка: {mcp_result.get('error', 'Unknown error')}\n\n{original_response}"
        
        clean_response = original_response.replace(mcp_data["match"].group(0), '')
        result_text = f"✅ Команда выполнена успешно!\n\n{clean_response}"
        
        tool_name = mcp_data["tool_name"]
        
        if tool_name == "create_collection":
            result_text += f"\nКоллекция '{mcp_result.get('collection')}' создана"
        elif tool_name == "get_stats":
            stats = mcp_result.get('stats', {})
            if stats:
                stats_text = "\n".join([f"- {name}: {count} документов" for name, count in stats.items()])
                result_text += f"\n\nСтатистика БД:\n{stats_text}"
        elif tool_name == "clean_old_sessions":
            deleted = mcp_result.get('deleted_count', 0)
            days = mcp_result.get('days', 7)
            result_text += f"\nУдалено {deleted} старых сессий (старше {days} дней)"
        
        return result_text


# Глобальный экземпляр
unified_mcp_service = UnifiedMCPService()