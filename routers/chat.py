"""Роутеры для чата"""
from fastapi import APIRouter, HTTPException, Depends
from models.schemas import ChatRequest, ChatResponse
from services.rag_service import rag_service
from database.connection import db_manager

router = APIRouter(prefix="/chat", tags=["chat"])


def get_database():
    """Dependency для проверки БД"""
    if not db_manager.get_database():
        raise HTTPException(status_code=503, detail="ArangoDB недоступна")
    return db_manager.get_database()


@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest, db=Depends(get_database)):
    """Основной endpoint для RAG системы"""
    try:
        result = rag_service.process_chat(
            message=request.message,
            user_id=request.user_id,
            model=request.model
        )
        
        return ChatResponse(**result)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail="Внутренняя ошибка сервера")