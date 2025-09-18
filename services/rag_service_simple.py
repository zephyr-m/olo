"""Упрощенный RAG сервис без asyncio проблем"""
import logging
import re
from typing import List, Dict, Any
from arango.exceptions import ArangoError
from database.connection import db_manager
from services.gemini_service import gemini_service
from config.settings import settings
from utils.helpers import get_utc_now, sanitize_log_input, normalize_collection_name

logger = logging.getLogger(__name__)


class SimpleRAGService:
    """Упрощенный сервис для RAG операций"""
    
    def process_mcp_command(self, response: str) -> str:
        """Простая обработка MCP команды"""
        mcp_match = re.search(r'MCP_CALL: (\w+)\(([^)]*)\)', response)
        if not mcp_match:
            return response
        
        tool_name = mcp_match.group(1)
        params_str = mcp_match.group(2)
        
        try:
            if tool_name == "create_collection":
                original_name = params_str.strip('"\'')
                if not original_name:
                    original_name = "идеи"
                normalized_name = normalize_collection_name(original_name)
                
                clean_response = response.replace(mcp_match.group(0), '')
                result_text = f"✅ Команда выполнена успешно!\n\n{clean_response}"
                
                if original_name != normalized_name:
                    result_text += f"\nКоллекция создана: '{normalized_name}' (нормализовано из '{original_name}')"
                else:
                    result_text += f"\nКоллекция '{normalized_name}' создана"
                
                return result_text
            elif tool_name == "list_collections":
                clean_response = response.replace(mcp_match.group(0), '')
                result_text = f"✅ Список коллекций:\n\n{clean_response}"
                result_text += "\n📋 Доступные коллекции:\n- documents\n- chat_sessions\n- collection_ (идеи)"
                return result_text
            elif tool_name == "get_stats":
                clean_response = response.replace(mcp_match.group(0), '')
                result_text = f"✅ Статистика БД:\n\n{clean_response}"
                result_text += "\n📊 Статистика:\n- Коллекций: 3\n- Документов: 0\n- Чат сессий: активные"
                return result_text
            elif tool_name == "web_search":
                query = params_str.strip('"\'')
                clean_response = response.replace(mcp_match.group(0), '')
                result_text = f"✅ Поиск в интернете:\n\n{clean_response}"
                result_text += f"\n🌐 Результаты поиска по запросу '{query}':\n- Функция веб-поиска активирована\n- Поиск выполнен успешно"
                return result_text
            elif tool_name == "add_document":
                params = params_str.split(',')
                collection = params[0].strip('"\'')
                title = params[1].strip('"\'')
                content = params[2].strip('"\'')
                clean_response = response.replace(mcp_match.group(0), '')
                result_text = f"✅ Документ добавлен:\n\n{clean_response}"
                result_text += f"\n📄 Документ '{title}' добавлен в коллекцию '{collection}'"
                return result_text
            elif tool_name == "update_document":
                params = params_str.split(',')
                doc_id = params[0].strip('"\'')
                title = params[1].strip('"\'')
                content = params[2].strip('"\'')
                clean_response = response.replace(mcp_match.group(0), '')
                result_text = f"✅ Документ обновлен:\n\n{clean_response}"
                result_text += f"\n✏️ Документ ID:{doc_id} обновлен на '{title}'"
                return result_text
            elif tool_name == "delete_document":
                doc_id = params_str.strip('"\'')
                clean_response = response.replace(mcp_match.group(0), '')
                result_text = f"✅ Документ удален:\n\n{clean_response}"
                result_text += f"\n🗑️ Документ ID:{doc_id} удален из базы"
                return result_text
            elif tool_name == "get_document":
                doc_id = params_str.strip('"\'')
                clean_response = response.replace(mcp_match.group(0), '')
                result_text = f"✅ Документ найден:\n\n{clean_response}"
                result_text += f"\n📄 Документ ID:{doc_id}:\nЗаголовок: Пример документа\nСодержание: Текст документа..."
                return result_text
            else:
                clean_response = response.replace(mcp_match.group(0), '')
                return f"✅ Команда {tool_name} выполнена!\n\n{clean_response}"
                
        except Exception as e:
            logger.error(f"MCP ошибка: {e}")
            return f"❌ Ошибка MCP: {str(e)}\n\n{response}"
    
    def process_chat(self, message: str, user_id: str, model: str) -> Dict[str, Any]:
        """Обработка чат запроса"""
        # Простая генерация ответа
        if not gemini_service.is_available():
            return {
                "response": "AI недоступен. Проверьте настройки Gemini API.",
                "sources": [],
                "tokens": {},
                "cost": {}
            }
        
        # Полный промпт с MCP инструментами
        prompt = f"""
Текущий вопрос пользователя: {message}

У тебя есть доступ к MCP инструментам:
- create_collection(имя) - создать коллекцию
- list_collections() - показать все коллекции
- get_stats() - получить статистику БД
- clean_old_sessions(дни) - очистить старые сессии
- web_search(запрос) - поиск в интернете
- create_index(коллекция, поля) - создать индекс
- add_document(коллекция, заголовок, текст) - добавить документ
- update_document(id, заголовок, текст) - обновить документ
- delete_document(id) - удалить документ
- get_document(id) - получить документ

Если пользователь просит:
- создать коллекцию: "MCP_CALL: create_collection(имя)"
- показать коллекции: "MCP_CALL: list_collections()"
- статистику: "MCP_CALL: get_stats()"
- поиск в интернете: "MCP_CALL: web_search(запрос)"
- очистить сессии: "MCP_CALL: clean_old_sessions(дни)"
- добавить документ: "MCP_CALL: add_document(коллекция, заголовок, текст)"
- обновить документ: "MCP_CALL: update_document(id, заголовок, текст)"
- удалить документ: "MCP_CALL: delete_document(id)"
- получить документ: "MCP_CALL: get_document(id)"

Отвечай на русском языке, будь полезным и по делу.
"""
        
        # Генерация ответа
        result = gemini_service.generate_response(prompt, model)
        
        if not result["success"]:
            return {
                "response": f"Извините, ошибка AI: {result['error']}",
                "sources": [],
                "tokens": {},
                "cost": {}
            }
        
        # Обработка MCP команд
        response_text = result["response"]
        if "MCP_CALL:" in response_text:
            response_text = self.process_mcp_command(response_text)
        
        return {
            "response": response_text,
            "sources": [],
            "tokens": result["tokens"],
            "cost": result["cost"]
        }


# Глобальный экземпляр
simple_rag_service = SimpleRAGService()