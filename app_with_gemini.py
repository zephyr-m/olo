#!/usr/bin/env python3
"""
Mobile RAG Server v0.2.0 - С интеграцией Gemini AI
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

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Инициализация Gemini
def init_gemini():
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key or api_key == 'your_gemini_api_key_here':
        logger.warning("GEMINI_API_KEY не настроен")
        return None
    
    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-pro')
        logger.info("Gemini API подключен успешно")
        return model
    except Exception as e:
        logger.error(f"Ошибка подключения к Gemini: {e}")
        return None

# Инициализация ArangoDB
def init_arango():
    try:
        client = ArangoClient(hosts=os.getenv('ARANGODB_URL', 'http://localhost:8529'))
        db = client.db(
            name=os.getenv('ARANGODB_DATABASE', 'mobile_rag'),
            username=os.getenv('ARANGODB_USERNAME', 'root'),
            password=os.getenv('ARANGODB_PASSWORD', 'rootpassword123')
        )
        db.properties()
        logger.info("ArangoDB подключение успешно")
        return db
    except Exception as e:
        logger.error(f"Ошибка подключения к ArangoDB: {e}")
        return None

db = init_arango()
gemini_model = init_gemini()

app = FastAPI(title="Mobile RAG Server", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str
    user_id: str = "default"

class ChatResponse(BaseModel):
    response: str
    sources: list = []

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "version": "0.2.0",
        "services": {
            "gemini": "healthy" if gemini_model else "offline",
            "arangodb": "healthy" if db else "offline",
        }
    }

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    if not db:
        raise HTTPException(status_code=503, detail="ArangoDB недоступна")
    
    try:
        # Поиск документов в ArangoDB
        search_query = """
        FOR doc IN documents
            FILTER CONTAINS(LOWER(doc.content), LOWER(@search_text)) OR 
                   CONTAINS(LOWER(doc.title), LOWER(@search_text))
            LIMIT 5
            RETURN {
                id: doc._key,
                title: doc.title,
                content: doc.content,
                relevance: 1
            }
        """
        
        cursor = db.aql.execute(search_query, bind_vars={'search_text': request.message})
        found_docs = list(cursor)
        
        # Обработка приветствий
        greetings = ['привет', 'hello', 'hi', 'здравствуй']
        if any(greeting in request.message.lower() for greeting in greetings):
            response = "Привет! 👋 Я RAG ассистент с Gemini AI. Могу отвечать на вопросы по загруженным документам!"
            sources = []
        elif found_docs and gemini_model:
            # Формируем контекст для Gemini
            context = "\n\n".join([f"Документ '{doc['title']}':\n{doc['content']}" for doc in found_docs])
            
            prompt = f"""
Контекст из базы знаний:
{context}

Вопрос пользователя: {request.message}

Ответь на вопрос пользователя, используя только информацию из предоставленного контекста. 
Если в контексте нет ответа, скажи об этом честно.
Отвечай на русском языке, кратко и по делу.
"""
            
            try:
                gemini_response = gemini_model.generate_content(prompt)
                response = gemini_response.text
                sources = [f"{doc['title']} (ID: {doc['id']})" for doc in found_docs]
            except Exception as e:
                logger.error(f"Ошибка Gemini API: {e}")
                response = f"Найдено {len(found_docs)} документов, но ошибка генерации ответа"
                sources = [doc['title'] for doc in found_docs]
        elif found_docs:
            # Fallback без Gemini
            context = "\n".join([f"- {doc['title']}: {doc['content'][:200]}..." for doc in found_docs])
            response = f"Найдено {len(found_docs)} документов:\n\n{context}"
            sources = [doc['title'] for doc in found_docs]
        else:
            response = "Документы по вашему запросу не найдены. Загрузите документы для поиска."
            sources = []
        
        # Сохраняем в историю
        chat_data = {
            "user_id": request.user_id,
            "message": request.message,
            "response": response,
            "found_docs_count": len(found_docs),
            "gemini_used": bool(gemini_model and found_docs),
            "created_at": datetime.now().isoformat()
        }
        
        db.collection('chat_sessions').insert(chat_data)
        
        return ChatResponse(response=response, sources=sources)
        
    except Exception as e:
        logger.error(f"Ошибка в chat: {e}")
        raise HTTPException(status_code=500, detail="Внутренняя ошибка сервера")

@app.post("/documents")
async def add_document(request):
    # Тот же код что и в оригинале
    pass

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8002))
    uvicorn.run(app, host="0.0.0.0", port=port)