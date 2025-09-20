"""
Унифицированный чат сервис для устранения дублирования
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from database.connection import db_manager
from services.unified_mcp_service import unified_mcp_service
from services.gemini_service import gemini_service
from services.rag_service import rag_service
from services.chat_memory import chat_memory
from utils.datetime_utils import get_utc_now, format_datetime
from utils.validators import sanitize_log_input
from utils.cache import cached, cache_key_for_search
from config.settings import settings

logger = logging.getLogger(__name__)


class UnifiedChatService:
    """Унифицированный сервис для обработки чатов"""
    
    def __init__(self):
        self.model_pricing = {
            "gemini-2.5-flash": {"input": 0.30, "output": 2.50, "name": "Gemini 2.5 Flash"},
            "gemini-2.5-pro": {"input": 1.25, "output": 10.00, "name": "Gemini 2.5 Pro"},
            "gemini-2.0-flash": {"input": 0.10, "output": 0.40, "name": "Gemini 2.0 Flash"},
            "gemini-2.0-flash-lite": {"input": 0.075, "output": 0.30, "name": "Gemini 2.0 Flash Lite"}
        }
    
    async def process_chat(self, message: str, user_id: str, model: str) -> Dict[str, Any]:
        """Унифицированная обработка чата"""
        try:
            # Поиск документов
            found_docs = await self._search_documents(message)
            
            # История чата
            chat_history = await self._get_chat_history(user_id)
            
            # Генерация ответа
            if gemini_service.is_available():
                response_data = await self._generate_ai_response(
                    message, chat_history, found_docs, model
                )
            else:
                response_data = self._generate_fallback_response(found_docs)
            
            # Сохранение сессии
            await self._save_chat_session(
                user_id, message, response_data, len(found_docs)
            )
            
            return response_data
            
        except Exception as e:
            logger.error(f"Chat processing error: {sanitize_log_input(str(e))}")
            return {
                "response": "Извините, произошла ошибка при обработке запроса",
                "sources": [],
                "tokens": {},
                "cost": {}
            }
    
    @cached(ttl=120)
    async def _search_documents(self, message: str) -> List[Dict[str, Any]]:
        """Поиск документов с кэшированием"""
        return rag_service.search_documents(message)
    
    async def _get_chat_history(self, user_id: str, limit: int = 15) -> List[Dict[str, Any]]:
        """Получение истории чата"""
        # Сначала пробуем получить из chat_memory (файловое хранилище)
        try:
            memory_history = chat_memory.get_chat_history(user_id, limit)
            if memory_history:
                logger.info(f"📚 Загружена история из памяти для пользователя: {sanitize_log_input(user_id)} ({len(memory_history)} сообщений)")
                return memory_history
        except Exception as e:
            logger.error(f"Ошибка загрузки из памяти: {e}")
        
        # При отключенной ArangoDB возвращаем пустую историю
        if settings.disable_arangodb:
            logger.info(f"Chat history empty (ArangoDB disabled) for user: {sanitize_log_input(user_id)}")
            return []
            
        db = db_manager.get_database()
        if not db or not db.has_collection('chat_sessions'):
            return []
        
        query = """
        FOR chat IN chat_sessions
            FILTER chat.user_id == @user_id
            SORT chat.created_at DESC
            LIMIT @limit
            RETURN {
                message: chat.message,
                response: chat.response,
                created_at: chat.created_at
            }
        """
        
        try:
            cursor = db.aql.execute(query, bind_vars={
                'user_id': user_id, 
                'limit': limit
            })
            return list(reversed(list(cursor)))
        except Exception as e:
            logger.error(f"Failed to get chat history: {e}")
            return []
    
    async def _generate_ai_response(
        self, 
        message: str, 
        history: List[Dict], 
        docs: List[Dict], 
        model: str
    ) -> Dict[str, Any]:
        """Генерация ответа через AI"""
        try:
            # Построение промпта
            prompt = self._build_prompt(message, history, docs)
            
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
                response_text = await self._process_mcp_command(response_text)
            
            # Подсчет стоимости
            tokens_info = result.get("tokens", {})
            cost_info = self._calculate_cost(
                tokens_info.get("input", 0),
                tokens_info.get("output", 0),
                model
            )
            
            sources = [doc['title'] for doc in docs] if docs else []
            
            return {
                "response": response_text,
                "sources": sources,
                "tokens": tokens_info,
                "cost": cost_info
            }
            
        except Exception as e:
            logger.error(f"AI response generation failed: {e}")
            return self._generate_fallback_response(docs)
    
    def _generate_fallback_response(self, docs: List[Dict]) -> Dict[str, Any]:
        """Fallback ответ без AI"""
        if docs:
            context = "\n".join([f"- {doc['title']}: {doc['content'][:200]}..." for doc in docs])
            response = f"Найдено {len(docs)} документов:\n\n{context}"
            sources = [doc['title'] for doc in docs]
        else:
            response = "AI недоступен. Проверьте настройки Gemini API."
            sources = []
        
        return {
            "response": response,
            "sources": sources,
            "tokens": {},
            "cost": {}
        }
    
    def _build_prompt(self, message: str, history: List[Dict], docs: List[Dict]) -> str:
        """Построение промпта для AI"""
        # Получаем контекст пользователя (имя, предпочтения)
        user_context = chat_memory.get_user_context(
            # Попробуем извлечь user_id из истории или использовать default
            history[0].get("metadata", {}).get("user_id", "default") if history else "default"
        )
        
        context_info = ""
        if user_context:
            if "name" in user_context:
                context_info = f"Пользователя зовут {user_context['name']}. "
            # Можно добавить другие предпочтения
        
        history_text = ""
        if history:
            history_text = "История разговора:\n"
            for h in history:
                history_text += f"Пользователь: {h['message']}\nАссистент: {h['response']}\n\n"
        
        if docs:
            context = "\n\n".join([f"Документ '{doc['title']}':\n{doc['content']}" for doc in docs])
            return f"""
{context_info}{history_text}Контекст из базы знаний:
{context}

Текущий вопрос пользователя: {message}

Ответь на текущий вопрос, учитывая историю разговора и контекст из документов.
{f"Обращайся к пользователю по имени {user_context['name']}." if user_context.get('name') else ""}
Отвечай на русском языке, дружелюбно и полезно.
"""
        else:
            return f"""
{context_info}{history_text}Текущий вопрос пользователя: {message}

У тебя есть доступ к MCP инструментам:
- create_collection(имя) - создать коллекцию
- create_index(коллекция, поля) - создать индекс
- get_stats() - получить статистику
- clean_old_sessions(дни) - очистить старые сессии
- web_search(запрос) - поиск в интернете

Если пользователь просит выполнить действие с БД или найти что-то в интернете, ответь: "MCP_CALL: имя_функции(параметры)"
{f"Обращайся к пользователю по имени {user_context['name']}." if user_context.get('name') else ""}
Отвечай на русском языке, будь полезным и по делу.
"""
    
    async def _process_mcp_command(self, response: str) -> str:
        """Обработка MCP команды в ответе"""
        mcp_data = unified_mcp_service.parse_mcp_command(response)
        if not mcp_data:
            return response
        
        try:
            mcp_result = await unified_mcp_service.execute_tool(
                mcp_data["tool_name"], 
                **mcp_data["params"]
            )
            
            return unified_mcp_service.format_mcp_response(
                response, mcp_data, mcp_result
            )
            
        except Exception as e:
            logger.error(f"MCP command processing failed: {e}")
            return f"❌ Ошибка MCP: {str(e)}\n\n{response}"
    
    def _calculate_cost(self, input_tokens: int, output_tokens: int, model: str) -> Dict[str, Any]:
        """Подсчет стоимости запроса"""
        if model not in self.model_pricing:
            return {"input_cost": 0, "output_cost": 0, "total_cost": 0, "model_name": model}
        
        pricing = self.model_pricing[model]
        input_cost = (input_tokens / 1000000) * pricing["input"]
        output_cost = (output_tokens / 1000000) * pricing["output"]
        
        return {
            "input_cost": round(input_cost, 6),
            "output_cost": round(output_cost, 6),
            "total_cost": round(input_cost + output_cost, 6),
            "model_name": pricing["name"]
        }
    
    async def _save_chat_session(
        self, 
        user_id: str, 
        message: str, 
        response_data: Dict[str, Any], 
        docs_count: int
    ) -> bool:
        """Сохранение сессии чата"""
        try:
            # Сохраняем в память чата (файловое хранилище)
            chat_memory.save_message(
                user_id=user_id,
                message=message,
                response=response_data["response"],
                metadata={
                    "user_id": user_id,
                    "model": response_data.get("tokens", {}).get("model", "unknown"),
                    "tokens": response_data.get("tokens", {}),
                    "cost": response_data.get("cost", {}),
                    "found_docs_count": docs_count
                }
            )
            
            # При отключенной ArangoDB просто логируем
            if settings.disable_arangodb:
                logger.info(f"💾 Chat session saved to memory: user={sanitize_log_input(user_id)}, docs_found={docs_count}")
                return True
            
            db = db_manager.get_database()
            if not db:
                return False
            
            chat_data = {
                "user_id": user_id,
                "message": message,
                "response": response_data["response"],
                "model": response_data.get("tokens", {}).get("model", "unknown"),
                "tokens": response_data.get("tokens", {}),
                "cost": response_data.get("cost", {}),
                "found_docs_count": docs_count,
                "created_at": format_datetime(get_utc_now())
            }
            
            collection = db.collection('chat_sessions')
            collection.insert(chat_data)
            return True
            
        except Exception as e:
            logger.error(f"Failed to save chat session: {e}")
            return False


# Глобальный экземпляр
unified_chat_service = UnifiedChatService()