"""Сервис для MCP операций (DEPRECATED - используйте unified_mcp_service)"""
import logging
from services.unified_mcp_service import unified_mcp_service

logger = logging.getLogger(__name__)


class MCPService:
    """Сервис для MCP операций (обертка для совместимости)"""
    
    def __init__(self):
        logger.warning("MCPService deprecated, use unified_mcp_service instead")
        self._unified = unified_mcp_service
    
    async def execute_tool(self, tool_name: str, **params):
        """Выполнение MCP инструмента (обертка)"""
        return await self._unified.execute_tool(tool_name, **params)
    
    # Методы для обратной совместимости
    async def create_collection(self, name: str):
        return await self._unified.execute_tool("create_collection", name=name)
    
    async def create_index(self, collection: str, fields: list):
        return await self._unified.execute_tool("create_index", collection=collection, fields=fields)
    
    async def get_stats(self):
        return await self._unified.execute_tool("get_stats")
    
    async def clean_old_sessions(self, days: int = 7):
        return await self._unified.execute_tool("clean_old_sessions", days=days)
    
    def parse_mcp_command(self, response: str):
        """Парсинг MCP команды (обертка)"""
        return self._unified.parse_mcp_command(response)


# Глобальный экземпляр
mcp_service = MCPService()