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
        """Поиск документов по запросу"""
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
                relevance: 1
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
            logger.error(f"Ошибка поиска документов: {sanitize_log_input(str(e))}")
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
        
        sources = [doc['title'] for doc in found_docs] if found_docs else []
        
        # Сохранение сессии
        self.save_chat_session(
            user_id, message, result["response"], 
            model, result["tokens"], result["cost"], len(found_docs)
        )
        
        return {
            "response": result["response"],
            "sources": sources,
            "tokens": result["tokens"],
            "cost": result["cost"]
        }


# Глобальный экземпляр
rag_service = RAGService()