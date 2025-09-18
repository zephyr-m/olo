"""Роутеры для health check"""
from fastapi import APIRouter
from models.schemas import HealthResponse
from database.connection import db_manager
from services.gemini_service import gemini_service

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Проверка работы сервера"""
    # Проверка ArangoDB
    arangodb_status = "healthy" if db_manager.is_healthy() else "offline"
    
    # Проверка Gemini
    gemini_status = "healthy" if gemini_service.is_available() else "offline"
    
    return HealthResponse(
        status="healthy",
        version="0.1.0",
        services={
            "gemini": gemini_status,
            "arangodb": arangodb_status,
            "mcp": "pending"
        }
    )


@router.get("/models")
async def get_models():
    """Получение списка доступных моделей"""
    try:
        from model_selector import get_available_models
        return {"models": get_available_models()}
    except ImportError:
        from config.settings import MODEL_PRICING
        return {"models": list(MODEL_PRICING.keys())}