"""Роутеры для чата"""
from fastapi import APIRouter, HTTPException, Depends
from models.schemas import ChatRequest, ChatResponse
from core.service_layer import service_layer
from core.metrics import performance_tracker
from core.logging import get_logger
from database.connection import db_manager

router = APIRouter(tags=["chat"])


def get_database():
    """Dependency для проверки БД"""
    db = db_manager.get_database()
    if not db:
        logger = get_logger(__name__)
        logger.error("Database connection failed")
        raise HTTPException(status_code=503, detail="ArangoDB недоступна")
    return db


@router.post("/chat", response_model=ChatResponse)
@performance_tracker.track_request("/chat")
async def chat(request: ChatRequest, db=Depends(get_database)):
    """Основной endpoint для RAG системы"""
    logger = get_logger(__name__, user_id=request.user_id, model=request.model)
    
    try:
        logger.info(f"Chat request: {request.message[:100]}...")
        
        result = await service_layer.process_chat_request(
            message=request.message,
            user_id=request.user_id,
            model=request.model
        )
        
        logger.info(
            "Chat completed",
            extra={
                "tokens": result.get("tokens", {}),
                "cost": result.get("cost", {}),
                "sources_count": len(result.get("sources", []))
            }
        )
        
        return ChatResponse(**result)
        
    except Exception as e:
        logger.error(f"Chat request failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Ошибка: {str(e)}")