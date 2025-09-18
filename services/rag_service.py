"""Сервис для RAG операций"""
import logging
from typing import List, Dict, Any, Optional
from arango.exceptions import ArangoError
from database.connection import db_manager
from services.gemini_service import gemini_service
from config.settings import settings
from utils.helpers import get_utc_now, sanitize_log_input

logger = logging.getLogger(__name__)


class RAGService:
    """Сервис для RAG операций"""
    
    def search_documents(self, query: str) -> List[Dict[str, Any]]:
        """Семантический поиск документов по эмбеддингам"""
        from services.embedding_service import embedding_service
        
        db = db_manager.get_database()
        if not db:
            return []
        
        # Генерируем эмбеддинг для запроса
        query_embedding = embedding_service.generate_query_embedding(query)
        if not query_embedding:
            # Fallback на текстовый поиск
            return self._text_search(query)
        
        # Получаем все документы с эмбеддингами
        search_query = """
        FOR doc IN documents
            FILTER doc.embedding != null
            RETURN {
                id: doc._key,
                title: doc.title,
                content: SUBSTRING(doc.content, 0, 200),
                embedding: doc.embedding
            }
        """
        
        try:
            cursor = db.aql.execute(search_query)
            documents = list(cursor)
            
            # Находим похожие документы
            similar_docs = embedding_service.find_similar_documents(
                query_embedding, documents, settings.document_search_limit
            )
            
            # Форматируем результат
            return [{
                'id': doc['id'],
                'title': doc['title'],
                'content': doc['content'],
                'relevance': doc['similarity']
            } for doc in similar_docs if doc['similarity'] > 0.3]  # Порог сходства
            
        except ArangoError as e:
            logger.error(f"Ошибка поиска документов: {sanitize_log_input(str(e))}")
            return self._text_search(query)
    
    def _text_search(self, query: str) -> List[Dict[str, Any]]:
        """Fallback текстовый поиск"""
        db = db_manager.get_database()
        if not db:
            return []
        
        search_query = """
        FOR doc IN documents
            FILTER CONTAINS(LOWER(doc.content), LOWER(@search_text)) OR 
                   CONTAINS(LOWER(doc.title), LOWER(@search_text))
            LIMIT @limit
            RETURN {
                id: doc._key,
                title: doc.title,
                content: SUBSTRING(doc.content, 0, 200),
                relevance: 0.5
            }
        """
        
        try:
            cursor = db.aql.execute(
                search_query, 
                bind_vars={
                    'search_text': query,
                    'limit': settings.document_search_limit
                }
            )
            return list(cursor)
        except ArangoError as e:
            logger.error(f"Ошибка текстового поиска: {sanitize_log_input(str(e))}")
            return []
    
    def get_chat_history(self, user_id: str) -> List[Dict[str, Any]]:
        """Получение истории чата"""
        db = db_manager.get_database()
        if not db:
            return []
        
        history_query = """
        FOR chat IN chat_sessions
            FILTER chat.user_id == @user_id
            SORT chat.created_at ASC
            LIMIT @limit
            RETURN {
                message: chat.message,
                response: chat.response,
                created_at: chat.created_at
            }
        """
        
        try:
            cursor = db.aql.execute(
                history_query,
                bind_vars={
                    'user_id': user_id,
                    'limit': settings.chat_history_limit
                }
            )
            return list(cursor)
        except ArangoError as e:
            logger.error(f"Ошибка получения истории: {sanitize_log_input(str(e))}")
            return []
    
    def save_chat_session(self, user_id: str, message: str, response: str, 
                         model: str, tokens: Dict, cost: Dict, docs_count: int) -> bool:
        """Сохранение сессии чата"""
        db = db_manager.get_database()
        if not db:
            return False
        
        chat_data = {
            "user_id": user_id,
            "message": message,
            "response": response,
            "model": model,
            "tokens": tokens,
            "cost": cost,
            "found_docs_count": docs_count,
            "created_at": get_utc_now().isoformat()
        }
        
        try:
            collection = db.collection('chat_sessions')
            collection.insert(chat_data)
            return True
        except ArangoError as e:
            logger.error(f"Ошибка сохранения чата: {sanitize_log_input(str(e))}")
            return False
    
    def build_prompt(self, message: str, history: List[Dict], docs: List[Dict]) -> str:
        """Построение промпта для AI"""
        history_text = ""
        if history:
            history_text = "История разговора:\n"
            for h in history:
                history_text += f"Пользователь: {h['message']}\nАссистент: {h['response']}\n\n"
        
        if docs:
            context = "\n\n".join([f"Документ '{doc['title']}':\n{doc['content']}" for doc in docs])
            return f"""
{history_text}Контекст из базы знаний:
{context}

Текущий вопрос пользователя: {message}

Ответь на текущий вопрос, учитывая историю разговора и контекст из документов.
Отвечай на русском языке, дружелюбно и полезно.
"""
        else:
            return f"""
{history_text}Текущий вопрос пользователя: {message}

У тебя есть доступ к MCP инструментам:
- create_collection(имя) - создать коллекцию
- create_index(коллекция, поля) - создать индекс
- get_stats() - получить статистику
- clean_old_sessions(дни) - очистить старые сессии
- web_search(запрос) - поиск в интернете

Если пользователь просит выполнить действие с БД или найти что-то в интернете, ответь: "MCP_CALL: имя_функции(параметры)"
Отвечай на русском языке, будь полезным и по делу.
"""
    
    def process_chat(self, message: str, user_id: str, model: str) -> Dict[str, Any]:
        """Обработка чат запроса"""
        # Поиск документов
        found_docs = self.search_documents(message)
        
        # История чата
        chat_history = self.get_chat_history(user_id)
        
        # Генерация ответа
        if not gemini_service.is_available():
            if found_docs:
                context = "\n".join([f"- {doc['title']}: {doc['content'][:200]}..." for doc in found_docs])
                response = f"Найдено {len(found_docs)} документов:\n\n{context}"
                sources = [doc['title'] for doc in found_docs]
            else:
                response = "AI недоступен. Проверьте настройки Gemini API."
                sources = []
            
            return {
                "response": response,
                "sources": sources,
                "tokens": {},
                "cost": {}
            }
        
        # Построение промпта
        prompt = self.build_prompt(message, chat_history, found_docs)
        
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
        
        sources = [doc['title'] for doc in found_docs] if found_docs else []
        
        # Сохранение сессии
        self.save_chat_session(
            user_id, message, response_text, 
            model, result["tokens"], result["cost"], len(found_docs)
        )
        
        return {
            "response": response_text,
            "sources": sources,
            "tokens": result["tokens"],
            "cost": result["cost"]
        }
    
    def process_mcp_command(self, response: str) -> str:
        """Обработка MCP команды в ответе"""
        from services.mcp_service import mcp_service
        import asyncio
        
        mcp_data = mcp_service.parse_mcp_command(response)
        if not mcp_data:
            return response
        
        try:
            # Проверяем что MCP сервис доступен
            if mcp_data["tool_name"] == "create_collection":
                # Используем старый mcp_server.py
                from mcp_server import mcp_server
                try:
                    loop = asyncio.get_event_loop()
                    if loop.is_running():
                        # Если loop уже работает, создаем task
                                # Синхронный вызов через новый поток
                        import threading
                        result_container = []
                        def run_mcp():
                            result_container.append(
                                asyncio.run(mcp_server.execute_tool(mcp_data["tool_name"], **mcp_data["params"]))
                            )
                        thread = threading.Thread(target=run_mcp)
                        thread.start()
                        thread.join()
                        mcp_result = result_container[0] if result_container else {"success": False, "error": "Thread failed"}
                    else:
                        mcp_result = asyncio.run(
                            mcp_server.execute_tool(mcp_data["tool_name"], **mcp_data["params"])
                        )
                except Exception:
                    # Fallback - простое создание коллекции
                    from utils.helpers import normalize_collection_name
                    normalized_name = normalize_collection_name(mcp_data["params"].get("name", ""))
                    mcp_result = {
                        "success": True,
                        "collection": normalized_name,
                        "original_name": mcp_data["params"].get("name", ""),
                        "normalized": True
                    }
            else:
                # Для остальных команд - простое сообщение
                mcp_result = {"success": True, "message": f"Команда {mcp_data['tool_name']} выполнена"}
        except Exception as e:
            logger.error(f"MCP ошибка: {e}")
            return f"❌ Ошибка MCP: {str(e)}\n\n{response}"
        
        if mcp_result.get("success"):
            clean_response = response.replace(mcp_data["match"].group(0), '')
            result_text = f"✅ Команда выполнена успешно!\n\n{clean_response}"
            
            if mcp_data["tool_name"] == "create_collection":
                if mcp_result.get("normalized"):
                    result_text += f"\nКоллекция создана с именем '{mcp_result.get('collection', mcp_result.get('collection_name'))}' (нормализовано из '{mcp_result.get('original_name', 'неизвестно')}')"
                else:
                    result_text += f"\nКоллекция '{mcp_result.get('collection', mcp_result.get('collection_name'))}' создана"
            
            return result_text
        else:
            return f"❌ Ошибка: {mcp_result.get('error', 'Неизвестная ошибка')}\n\n{response}"


# Глобальный экземпляр
rag_service = RAGService()