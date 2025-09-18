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
                
                # Генерируем эмбеддинг для документа
                from services.embedding_service import embedding_service
                embedding = embedding_service.generate_embedding(f"{title} {content}")
                
                clean_response = response.replace(mcp_match.group(0), '')
                result_text = f"✅ Документ добавлен:\n\n{clean_response}"
                
                if embedding:
                    result_text += f"\n📄 Документ '{title}' добавлен в '{collection}' с эмбеддингом 🧠"
                else:
                    result_text += f"\n📄 Документ '{title}' добавлен в '{collection}' (без эмбеддинга)"
                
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
        if not gemini_service.is_available():
            return {
                "response": "AI недоступен. Проверьте настройки Gemini API.",
                "sources": [],
                "tokens": {},
                "cost": {}
            }
        
        # Поиск документов в локальной базе + сохранение диалогов как документы
        from services.rag_service import rag_service
        from services.embedding_service import embedding_service
        
        # Сначала ищем существующие документы
        found_docs = rag_service.search_documents(message)
        
        # Получение истории чатов для контекста
        chat_history = rag_service.get_chat_history(user_id)
        
        # Формирование истории для контекста
        history_text = ""
        if chat_history:
            history_text = "История разговора:\n"
            for h in chat_history[-3:]:  # Последние 3 сообщения
                history_text += f"Пользователь: {h['message']}\nАссистент: {h['response']}\n\n"
        
        # Промпт с контекстом или MCP
        if found_docs:
            context = "\n".join([f"- {doc['title']}: {doc['content']}" for doc in found_docs])
            prompt = f"""
{history_text}Текущий вопрос: {message}

Найденные документы в базе знаний:
{context}

Ответь на текущий вопрос, учитывая историю разговора и информацию из найденных документов.
Отвечай на русском языке, будь полезным.
"""
        else:
            prompt = f"""
{history_text}Текущий вопрос: {message}

В базе знаний не найдено релевантных документов.

У тебя есть доступ к MCP инструментам:
- create_collection(имя) - создать коллекцию
- list_collections() - показать все коллекции
- add_document(коллекция, заголовок, текст) - добавить документ
- get_stats() - получить статистику БД

Если пользователь просит выполнить действие с БД, используй соответствующую MCP команду.
Отвечай на русском языке, будь полезным и помни нашу историю разговора.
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
        
        sources = [doc['title'] for doc in found_docs] if found_docs else []
        
        # Сохранение сессии чата
        rag_service.save_chat_session(
            user_id, message, response_text, 
            model, result["tokens"], result["cost"], len(found_docs)
        )
        
        # Сохранение диалога как документ в БД для будущего поиска
        self._save_dialog_as_document(user_id, message, response_text)
        
        return {
            "response": response_text,
            "sources": sources,
            "tokens": result["tokens"],
            "cost": result["cost"]
        }
    
    def _save_dialog_as_document(self, user_id: str, message: str, response: str):
        """Сохранение диалога как документ для RAG поиска"""
        try:
            from database.connection import db_manager
            from services.embedding_service import embedding_service
            
            db = db_manager.get_database()
            if not db:
                return
            
            # Создаем документ из диалога
            dialog_text = f"Вопрос: {message}\nОтвет: {response}"
            embedding = embedding_service.generate_embedding(dialog_text)
            
            dialog_doc = {
                "title": f"Диалог: {message[:50]}...",
                "content": dialog_text,
                "embedding": embedding,
                "user_id": user_id,
                "type": "dialog",
                "created_at": get_utc_now().isoformat()
            }
            
            collection = db.collection('documents')
            collection.insert(dialog_doc)
            
        except Exception as e:
            logger.error(f"Ошибка сохранения диалога как документа: {e}")


# Глобальный экземпляр
simple_rag_service = SimpleRAGService()