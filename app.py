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

# Глобальное подключение к БД
db = init_arango()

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

class DocumentRequest(BaseModel):
    content: str
    title: str = ""
    metadata: dict = {}

class ChatResponse(BaseModel):
    response: str
    sources: list = []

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
            "gemini": "pending",  # TODO: добавить проверку Gemini API
            "arangodb": arangodb_status,
            "mcp": "pending"  # TODO: добавить проверку MCP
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
        
        # Сохраняем сессию чата
        chat_data = {
            "user_id": request.user_id,
            "message": request.message,
            "found_docs_count": len(found_docs),
            "created_at": datetime.now().isoformat()
        }
        
        chat_collection = db.collection('chat_sessions')
        chat_collection.insert(chat_data)
        
        # Формируем ответ
        if found_docs:
            context = "\n".join([f"- {doc['title']}: {doc['content']}" for doc in found_docs])
            response = f"Найдено {len(found_docs)} документов по запросу '{request.message}':\n\n{context}"
            sources = [f"{doc['title']} (ID: {doc['id']})" for doc in found_docs]
        else:
            response = f"По запросу '{request.message}' документы не найдены. Добавьте документы через /documents endpoint."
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

# MCP endpoint для агента
@app.get("/mcp/status")
async def mcp_status():
    """
    Статус MCP соединения для администрирования БД
    TODO: Реализовать MCP протокол
    """
    return {
        "mcp_enabled": True,
        "arangodb_connection": "pending",
        "admin_capabilities": [
            "database_management",
            "collection_management", 
            "index_management",
            "query_optimization"
        ]
    }

if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")
    
    logger.info(f"Запуск сервера на {host}:{port}")
    uvicorn.run(app, host=host, port=port)