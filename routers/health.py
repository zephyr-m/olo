"""Роутеры для health check"""
from fastapi import APIRouter
from models.schemas import HealthResponse
from core.service_layer import service_layer

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Проверка работы сервера через сервисный слой"""
    health_data = await service_layer.check_system_health()
    
    return HealthResponse(
        status=health_data.get("status", "unknown"),
        version=health_data.get("version", "0.1.0"),
        services=health_data.get("services", {})
    )


@router.get("/models")
async def get_models():
    """Получение списка доступных моделей"""
    # Простой список моделей
    models = [
        "gemini-2.5-flash",
        "gemini-2.5-pro", 
        "gemini-2.0-flash",
        "gemini-2.0-flash-lite"
    ]
    return {"models": models}