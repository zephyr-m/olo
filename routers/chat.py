"""Роутеры для чата"""
from fastapi import APIRouter, HTTPException, Depends
from models.schemas import ChatRequest, ChatResponse
from services.rag_service_simple import simple_rag_service
from database.connection import db_manager

router = APIRouter(tags=["chat"])


def get_database():
    """Dependency для проверки БД"""
    if not db_manager.get_database():
        raise HTTPException(status_code=503, detail="ArangoDB недоступна")
    return db_manager.get_database()


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, db=Depends(get_database)):
    """Основной endpoint для RAG системы"""
    try:
        result = simple_rag_service.process_chat(
            message=request.message,
            user_id=request.user_id,
            model=request.model
        )
        
        return ChatResponse(**result)
        
    except Exception as e:
        import traceback
        import logging
        logger = logging.getLogger(__name__)
        error_details = traceback.format_exc()
        logger.error(f"Ошибка в chat endpoint: {e}\n{error_details}")
        raise HTTPException(status_code=500, detail=f"Ошибка: {str(e)}")