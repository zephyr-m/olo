#!/usr/bin/env python3
"""
Mobile RAG Server MVP v0.0.1
FastAPI сервер с интеграцией Gemini AI + ArangoDB + MCP
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
from dotenv import load_dotenv
import logging
from datetime import datetime
from arango import ArangoClient
from arango.exceptions import ArangoError
import google.generativeai as genai

# Загрузка переменных окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Инициализация ArangoDB
def init_arango():
    try:
        client = ArangoClient(hosts=os.getenv('ARANGODB_URL', 'http://localhost:8529'))
        db = client.db(
            name=os.getenv('ARANGODB_DATABASE', 'mobile_rag'),
            username=os.getenv('ARANGODB_USERNAME', 'root'),
            password=os.getenv('ARANGODB_PASSWORD', 'rootpassword123')
        )
        
        # Проверяем подключение
        db.properties()
        logger.info("ArangoDB подключение успешно")
        return db
    except Exception as e:
        logger.error(f"Ошибка подключения к ArangoDB: {e}")
        return None

# Модели и их цены
MODEL_PRICING = {
    "gemini-2.5-flash": {"input": 0.30, "output": 2.50, "name": "Gemini 2.5 Flash"},
    "gemini-2.5-pro": {"input": 1.25, "output": 10.00, "name": "Gemini 2.5 Pro"},
    "gemini-2.0-flash": {"input": 0.10, "output": 0.40, "name": "Gemini 2.0 Flash"},
    "gemini-2.0-flash-lite": {"input": 0.075, "output": 0.30, "name": "Gemini 2.0 Flash Lite"}
}

# Инициализация Gemini
def init_gemini():
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key or api_key == 'your_gemini_api_key_here':
        logger.warning("GEMINI_API_KEY не настроен")
        return None
    
    try:
        genai.configure(api_key=api_key)
        logger.info("Gemini API подключен успешно")
        return True
    except Exception as e:
        logger.error(f"Ошибка подключения к Gemini: {e}")
        return None

def get_gemini_model(model_name: str):
    """Создает модель Gemini по имени"""
    try:
        return genai.GenerativeModel(model_name)
    except Exception as e:
        logger.error(f"Ошибка создания модели {model_name}: {e}")
        return None

def normalize_collection_name(name: str) -> str:
    """Нормализует имя коллекции для ArangoDB (только английские символы)"""
    import re
    from unidecode import unidecode
    
    # Преобразуем кириллицу в латиницу
    try:
        name = unidecode(name)
    except:
        pass
    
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

def calculate_cost(input_tokens: int, output_tokens: int, model_name: str) -> dict:
    """Подсчет стоимости запроса"""
    if model_name not in MODEL_PRICING:
        return {"input_cost": 0, "output_cost": 0, "total_cost": 0}
    
    pricing = MODEL_PRICING[model_name]
    input_cost = (input_tokens / 1000000) * pricing["input"]
    output_cost = (output_tokens / 1000000) * pricing["output"]
    
    return {
        "input_cost": round(input_cost, 6),
        "output_cost": round(output_cost, 6),
        "total_cost": round(input_cost + output_cost, 6)
    }

# Глобальные подключения
db = init_arango()
gemini_available = init_gemini()

app = FastAPI(
    title="Mobile RAG Server",
    description="MVP серверная часть для мобильного приложения с RAG системой",
    version="0.0.1"
)

# CORS для мобильного приложения
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # В продакшене указать конкретные домены
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Модели данных
class ChatRequest(BaseModel):
    message: str
    user_id: str = "default"
    model: str = "gemini-2.5-flash"

class DocumentRequest(BaseModel):
    content: str
    title: str = ""
    metadata: dict = {}

class ChatResponse(BaseModel):
    response: str
    sources: list = []
    tokens: dict = {}
    cost: dict = {}

# Models endpoint
@app.get("/models")
async def get_models():
    """Получение списка доступных моделей"""
    from model_selector import get_available_models
    return {"models": get_available_models()}

# Health check endpoint
@app.get("/health")
async def health_check():
    """Проверка работы сервера"""
    
    # Проверка ArangoDB
    arangodb_status = "healthy" if db else "offline"
    if db:
        try:
            collections = db.collections()
            arangodb_status = "healthy"
        except:
            arangodb_status = "error"
    
    return {
        "status": "healthy",
        "version": "0.0.1",
        "services": {
            "gemini": "healthy" if gemini_available else "offline",
            "arangodb": arangodb_status,
            "mcp": "pending"
        }
    }

# RAG chat endpoint
@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Основной endpoint для RAG системы с поиском по ArangoDB
    """
    if not db:
        raise HTTPException(status_code=503, detail="ArangoDB недоступна")
        
    try:
        # Поиск похожих документов в ArangoDB
        search_query = f"""
        FOR doc IN documents
            FILTER CONTAINS(LOWER(doc.content), LOWER(@search_text)) OR 
                   CONTAINS(LOWER(doc.title), LOWER(@search_text))
            LIMIT 3
            RETURN {{
                id: doc._key,
                title: doc.title,
                content: SUBSTRING(doc.content, 0, 200),
                relevance: 1
            }}
        """
        
        # Выполняем поиск
        cursor = db.aql.execute(search_query, bind_vars={'search_text': request.message})
        found_docs = list(cursor)
        
        # Получаем историю чата (последние 15 сообщений)
        history_query = """
        FOR chat IN chat_sessions
            FILTER chat.user_id == @user_id
            SORT chat.created_at DESC
            LIMIT 15
            RETURN {
                message: chat.message,
                response: chat.response,
                created_at: chat.created_at
            }
        """
        
        chat_collection = db.collection('chat_sessions')
        history_cursor = db.aql.execute(history_query, bind_vars={'user_id': request.user_id})
        chat_history = list(reversed(list(history_cursor)))  # Обращаем для хронологического порядка
        
        # Приоритет 1: Gemini отвечает на ВСЕ сообщения с контекстом
        if gemini_available:
            # Создаем модель по выбору пользователя
            gemini_model = get_gemini_model(request.model)
            if not gemini_model:
                raise HTTPException(status_code=400, detail=f"Модель {request.model} недоступна")
            try:
                # Формируем историю разговора
                history_text = ""
                if chat_history:
                    history_text = "История разговора:\n"
                    for h in chat_history:
                        history_text += f"Пользователь: {h['message']}\nАссистент: {h['response']}\n\n"
                
                # Если есть документы - используем их как контекст
                if found_docs:
                    context = "\n\n".join([f"Документ '{doc['title']}':\n{doc['content']}" for doc in found_docs])
                    prompt = f"""
{history_text}Контекст из базы знаний:
{context}

Текущий вопрос пользователя: {request.message}

Ответь на текущий вопрос, учитывая историю разговора и контекст из документов.
Отвечай на русском языке, дружелюбно и полезно.
"""
                else:
                    # Обычный чат с историей + MCP возможности
                    prompt = f"""
{history_text}Текущий вопрос пользователя: {request.message}

У тебя есть доступ к MCP инструментам:
- create_collection(имя) - создать коллекцию
- create_index(коллекция, поля) - создать индекс
- get_stats() - получить статистику
- clean_old_sessions(дни) - очистить старые сессии
- web_search(запрос) - поиск в интернете

Если пользователь просит выполнить действие с БД или найти что-то в интернете, ответь: "MCP_CALL: имя_функции(параметры)"
Отвечай на русском языке, будь полезным и по делу.
"""
                
                gemini_response = gemini_model.generate_content(prompt)
                ai_response = gemini_response.text
                
                # Подсчитываем токены и стоимость
                usage = gemini_response.usage_metadata
                input_tokens = usage.prompt_token_count if usage else 0
                output_tokens = usage.candidates_token_count if usage else 0
                total_tokens = usage.total_token_count if usage else 0
                
                tokens_info = {
                    "input": input_tokens,
                    "output": output_tokens,
                    "total": total_tokens,
                    "model": request.model
                }
                
                cost_info = calculate_cost(input_tokens, output_tokens, request.model)
                cost_info["model_name"] = MODEL_PRICING.get(request.model, {}).get("name", request.model)
                
                # Проверяем на MCP вызовы
                if "MCP_CALL:" in ai_response:
                    from mcp_server import mcp_server
                    import re
                    
                    # Извлекаем MCP команду
                    mcp_match = re.search(r'MCP_CALL: (\w+)\(([^)]*)\)', ai_response)
                    if mcp_match:
                        tool_name = mcp_match.group(1)
                        params_str = mcp_match.group(2)
                        
                        # Парсим параметры
                        params = {}
                        if params_str.strip():
                            if tool_name == "create_collection":
                                raw_name = params_str.strip('"\'\'') 
                                normalized_name = normalize_collection_name(raw_name)
                                params = {"name": normalized_name}
                            elif tool_name == "create_index":
                                parts = [p.strip('"\'\'') for p in params_str.split(',')]
                                if len(parts) >= 2:
                                    params = {"collection": parts[0], "fields": [parts[1]]}
                            elif tool_name == "clean_old_sessions":
                                params = {"days": int(params_str.strip())}
                            elif tool_name == "web_search":
                                params = {"query": params_str.strip('"\'\'')}
                        
                        # Выполняем MCP команду или веб-поиск
                        if tool_name == "web_search":
                            from web_search import web_search
                            search_results = await web_search.search_web(params.get("query", ""))
                            if search_results:
                                web_content = "\n\n".join([f"{r['title']}:\n{r['content']}" for r in search_results[:3]])
                                mcp_result = {"success": True, "web_results": search_results, "content": web_content}
                            else:
                                mcp_result = {"success": False, "error": "Ничего не найдено"}
                        else:
                            from mcp_server import mcp_server
                            mcp_result = await mcp_server.execute_tool(tool_name, **params)
                        
                        if mcp_result.get("success"):
                            response = f"✅ Команда выполнена успешно!\n\n{ai_response.replace(mcp_match.group(0), '')}"
                            if tool_name == "create_collection":
                                response += f"\nКоллекция '{params.get('name')}' создана."
                            elif tool_name == "web_search":
                                response = f"🌐 Найдено в интернете:\n\n{mcp_result.get('content', '')}"
                        else:
                            response = f"❌ Ошибка: {mcp_result.get('error', 'Неизвестная ошибка')}\n\n{ai_response}"
                    else:
                        response = ai_response
                else:
                    response = ai_response
                
                sources = [f"{doc['title']}" for doc in found_docs] if found_docs else []
                
                # Сохраняем сессию чата с ответом
                chat_data = {
                    "user_id": request.user_id,
                    "message": request.message,
                    "response": response,
                    "model": request.model,
                    "tokens": tokens_info,
                    "cost": cost_info,
                    "found_docs_count": len(found_docs),
                    "created_at": datetime.now().isoformat()
                }
                chat_collection.insert(chat_data)
                
                logger.info(f"Gemini {request.model} ответ для: {request.message} | Токены: {input_tokens}→{output_tokens} | Стоимость: ${cost_info['total_cost']}")
                
                return ChatResponse(
                    response=response,
                    sources=sources,
                    tokens=tokens_info,
                    cost=cost_info
                )
                
            except Exception as e:
                logger.error(f"Ошибка Gemini API: {e}")
                response = f"Извините, ошибка AI: {str(e)}"
                return ChatResponse(response=response, sources=[], tokens={}, cost={})
        else:
            # Fallback без Gemini
            if found_docs:
                context = "\n".join([f"- {doc['title']}: {doc['content'][:200]}..." for doc in found_docs])
                response = f"Найдено {len(found_docs)} документов:\n\n{context}"
                sources = [doc['title'] for doc in found_docs]
            else:
                response = "AI недоступен. Проверьте настройки Gemini API."
                sources = []
            
            return ChatResponse(response=response, sources=sources, tokens={}, cost={})
        
    except ArangoError as e:
        logger.error(f"ArangoDB ошибка в chat: {e}")
        raise HTTPException(status_code=500, detail=f"ArangoDB ошибка: {str(e)}")
    except Exception as e:
        logger.error(f"Ошибка в chat endpoint: {e}")
        raise HTTPException(status_code=500, detail="Внутренняя ошибка сервера")

# Document management endpoint
@app.post("/documents")
async def add_document(request: DocumentRequest):
    """
    Добавление документов в базу знаний ArangoDB
    """
    if not db:
        raise HTTPException(status_code=503, detail="ArangoDB недоступна")
        
    try:
        # Подготавливаем документ для сохранения
        document_data = {
            "title": request.title,
            "content": request.content,
            "metadata": request.metadata,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        }
        
        # Сохраняем в ArangoDB
        collection = db.collection('documents')
        result = collection.insert(document_data)
        
        logger.info(f"Документ сохранён: {request.title} с ID: {result['_key']}")
        
        return {
            "status": "success",
            "message": f"Документ '{request.title}' добавлен в базу знаний",
            "document_id": result['_key'],
            "document_key": result['_id']
        }
        
    except ArangoError as e:
        logger.error(f"ArangoDB ошибка: {e}")
        raise HTTPException(status_code=500, detail=f"ArangoDB ошибка: {str(e)}")
    except Exception as e:
        logger.error(f"Ошибка при добавлении документа: {e}")
        raise HTTPException(status_code=500, detail="Ошибка при добавлении документа")

if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")
    
    logger.info(f"Запуск сервера на {host}:{port}")
    uvicorn.run(app, host=host, port=port)
                                params = {"query": params_str.strip('"\'\'')}
                        
                        # Выполняем MCP команду или веб-поиск
                        if tool_name == "web_search":
                            from web_search import web_search
                            search_results = await web_search.search_web(params.get("query", ""))
                            if search_results:
                                web_content = "\n\n".join([f"{r['title']}:\n{r['content']}" for r in search_results[:3]])
                                mcp_result = {"success": True, "web_results": search_results, "content": web_content}
                            else:
                                mcp_result = {"success": False, "error": "Ничего не найдено"}
                        else:
                            mcp_result = await mcp_server.execute_tool(tool_name, **params)
                        
                        if mcp_result.get("success"):
                            response = f"✅ Команда выполнена успешно!\n\n{ai_response.replace(mcp_match.group(0), '')}"
                            if tool_name == "create_collection":
                                response += f"\nКоллекция '{params.get('name')}' создана."
                        else:
                            response = f"❌ Ошибка: {mcp_result.get('error', 'Неизвестная ошибка')}\n\n{ai_response}"
                    else:
                        response = ai_response
                else:
                    response = ai_response
                
                sources = [f"{doc['title']}" for doc in found_docs] if found_docs else []
                
                # Сохраняем сессию чата с ответом
                chat_data = {
                    "user_id": request.user_id,
                    "message": request.message,
                    "response": response,
                    "found_docs_count": len(found_docs),
                    "created_at": datetime.now().isoformat()
                }
                chat_collection.insert(chat_data)
                
                logger.info(f"Gemini ответ для: {request.message}")
                
            except Exception as e:
                logger.error(f"Ошибка Gemini API: {e}")
                # Fallback на простые ответы
                greetings = ['привет', 'hello', 'hi', 'здравствуй']
                if any(g in request.message.lower() for g in greetings):
                    response = "Привет! 👋 Я AI ассистент. Gemini временно недоступен, но могу помочь с поиском по документам."
                else:
                    response = "Извините, AI временно недоступен. Попробуйте позже или загрузите документы для поиска."
                sources = []
                
                # Сохраняем fallback ответ
                chat_data = {
                    "user_id": request.user_id,
                    "message": request.message,
                    "response": response,
                    "found_docs_count": len(found_docs),
                    "created_at": datetime.now().isoformat()
                }
                chat_collection.insert(chat_data)
        else:
            # Fallback без Gemini - только поиск по документам
            if found_docs:
                context = "\n".join([f"- {doc['title']}: {doc['content'][:200]}..." for doc in found_docs])
                response = f"Найдено {len(found_docs)} документов:\n\n{context}"
                sources = [doc['title'] for doc in found_docs]
            else:
                response = "AI недоступен. Загрузите документы для поиска или проверьте настройки Gemini API."
                sources = []
        
        logger.info(f"Чат запрос от {request.user_id}: '{request.message}', найдено {len(found_docs)} документов")
        
        return ChatResponse(
            response=response,
            sources=sources
        )
        
    except ArangoError as e:
        logger.error(f"ArangoDB ошибка в chat: {e}")
        raise HTTPException(status_code=500, detail=f"ArangoDB ошибка: {str(e)}")
    except Exception as e:
        logger.error(f"Ошибка в chat endpoint: {e}")
        raise HTTPException(status_code=500, detail="Внутренняя ошибка сервера")

# Document management endpoint
@app.post("/documents")
async def add_document(request: DocumentRequest):
    """
    Добавление документов в базу знаний ArangoDB
    """
    if not db:
        raise HTTPException(status_code=503, detail="ArangoDB недоступна")
        
    try:
        # Подготавливаем документ для сохранения
        document_data = {
            "title": request.title,
            "content": request.content,
            "metadata": request.metadata,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        }
        
        # Сохраняем в ArangoDB
        collection = db.collection('documents')
        result = collection.insert(document_data)
        
        logger.info(f"Документ сохранён: {request.title} с ID: {result['_key']}")
        
        return {
            "status": "success",
            "message": f"Документ '{request.title}' добавлен в базу знаний",
            "document_id": result['_key'],
            "document_key": result['_id']
        }
        
    except ArangoError as e:
        logger.error(f"ArangoDB ошибка: {e}")
        raise HTTPException(status_code=500, detail=f"ArangoDB ошибка: {str(e)}")
    except Exception as e:
        logger.error(f"Ошибка при добавлении документа: {e}")
        raise HTTPException(status_code=500, detail="Ошибка при добавлении документа")

# Получение списка документов
@app.get("/documents")
async def get_documents(limit: int = 10, offset: int = 0):
    """
    Получение списка документов с пагинацией
    """
    if not db:
        raise HTTPException(status_code=503, detail="ArangoDB недоступна")
        
    try:
        # Получаем список документов
        query = """
        FOR doc IN documents
            LIMIT @offset, @limit
            RETURN {
                id: doc._key,
                title: doc.title,
                content: SUBSTRING(doc.content, 0, 150),
                created_at: doc.created_at,
                metadata: doc.metadata
            }
        """
        
        cursor = db.aql.execute(query, bind_vars={'limit': limit, 'offset': offset})
        documents = list(cursor)
        
        # Получаем общий количество
        count_query = "RETURN LENGTH(documents)"
        total_cursor = db.aql.execute(count_query)
        total_count = list(total_cursor)[0]
        
        return {
            "documents": documents,
            "total": total_count,
            "limit": limit,
            "offset": offset
        }
        
    except ArangoError as e:
        logger.error(f"ArangoDB ошибка при получении документов: {e}")
        raise HTTPException(status_code=500, detail=f"ArangoDB ошибка: {str(e)}")
    except Exception as e:
        logger.error(f"Ошибка при получении документов: {e}")
        raise HTTPException(status_code=500, detail="Ошибка при получении документов")

# MCP endpoints
from mcp_server import mcp_server

@app.get("/mcp/status")
async def mcp_status():
    """Статус MCP сервера"""
    stats = await mcp_server.execute_tool("get_stats")
    return {
        "mcp_enabled": True,
        "arangodb_connection": "healthy" if mcp_server.db else "offline",
        "stats": stats.get("stats", {}),
        "tools": list(mcp_server.tools.keys())
    }

@app.post("/mcp/execute")
async def mcp_execute(tool: str, params: dict = {}):
    """Выполнение MCP инструмента"""
    result = await mcp_server.execute_tool(tool, **params)
    return result

@app.get("/mcp/optimize")
async def mcp_auto_optimize():
    """Автоматическая оптимизация БД"""
    results = []
    
    # Очистка старых сессий
    cleanup = await mcp_server.execute_tool("clean_old_sessions", days=7)
    results.append({"action": "cleanup_sessions", "result": cleanup})
    
    # Создание индексов для оптимизации
    indexes = [
        {"collection": "chat_sessions", "fields": ["user_id", "created_at"]},
        {"collection": "documents", "fields": ["created_at"]}
    ]
    
    for idx in indexes:
        index_result = await mcp_server.execute_tool(
            "create_index", 
            collection=idx["collection"], 
            fields=idx["fields"]
        )
        results.append({"action": f"create_index_{idx['collection']}", "result": index_result})
    
    return {"optimization_results": results}

if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")
    
    logger.info(f"Запуск сервера на {host}:{port}")
    uvicorn.run(app, host=host, port=port)