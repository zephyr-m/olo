"""
API роутер для управления системой
"""
import asyncio
import logging
import subprocess
import sys
from typing import Dict, Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from services.vector_store import vector_store
from services.gemini_service import gemini_service
from services.embedding_service import embedding_service
from services.chat_memory import chat_memory
from core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/system", tags=["system"])


class SystemControlRequest(BaseModel):
    """Запрос на управление системой"""
    action: str  # start_all, stop_all, restart_all


@router.post("/control")
async def control_system(request: SystemControlRequest) -> Dict[str, Any]:
    """Управление системой"""
    try:
        action = request.action.lower()
        
        if action == "start_all":
            return await start_all_services()
        elif action == "stop_all":
            return await stop_all_services()
        elif action == "restart_all":
            return await restart_all_services()
        else:
            raise HTTPException(status_code=400, detail=f"Неизвестное действие: {action}")
            
    except Exception as e:
        logger.error(f"Ошибка управления системой: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status")
async def get_system_status() -> Dict[str, Any]:
    """Получение статуса всех компонентов системы"""
    try:
        status = {
            "timestamp": asyncio.get_event_loop().time(),
            "services": {}
        }
        
        # Проверка ChromaDB
        try:
            stats = vector_store.get_stats()
            status["services"]["chromadb"] = {
                "status": "healthy",
                "documents": stats.get("document_count", 0),
                "collections": stats.get("total_collections", 0)
            }
        except Exception as e:
            status["services"]["chromadb"] = {
                "status": "error",
                "error": str(e)
            }
        
        # Проверка Gemini AI
        try:
            if gemini_service.is_available():
                status["services"]["gemini"] = {"status": "healthy"}
            else:
                status["services"]["gemini"] = {"status": "unavailable"}
        except Exception as e:
            status["services"]["gemini"] = {
                "status": "error", 
                "error": str(e)
            }
        
        # Проверка Embedding сервиса
        try:
            # Тестовый эмбеддинг
            test_embedding = embedding_service.generate_embedding("test")
            if test_embedding:
                status["services"]["embedding"] = {"status": "healthy"}
            else:
                status["services"]["embedding"] = {"status": "error"}
        except Exception as e:
            status["services"]["embedding"] = {
                "status": "error",
                "error": str(e)
            }
        
        # Проверка памяти чата
        try:
            memory_stats = chat_memory.get_stats()
            status["services"]["chat_memory"] = {
                "status": "healthy",
                "users": memory_stats.get("total_users", 0),
                "size_mb": memory_stats.get("total_size_mb", 0)
            }
        except Exception as e:
            status["services"]["chat_memory"] = {
                "status": "error",
                "error": str(e)
            }
        
        # Общий статус
        all_healthy = all(
            service.get("status") == "healthy" 
            for service in status["services"].values()
        )
        status["overall"] = "healthy" if all_healthy else "warning"
        
        return status
        
    except Exception as e:
        logger.error(f"Ошибка получения статуса: {e}")
        raise HTTPException(status_code=500, detail=str(e))


async def start_all_services() -> Dict[str, Any]:
    """Запуск всех сервисов"""
    results = {}
    
    # Инициализация ChromaDB
    try:
        stats = vector_store.get_stats()
        results["chromadb"] = {
            "status": "started",
            "message": f"ChromaDB работает, документов: {stats.get('document_count', 0)}"
        }
    except Exception as e:
        results["chromadb"] = {
            "status": "error",
            "message": f"Ошибка ChromaDB: {str(e)}"
        }
    
    # Инициализация Gemini AI
    try:
        if gemini_service.is_available():
            results["gemini"] = {
                "status": "started",
                "message": "Gemini AI готов к работе"
            }
        else:
            results["gemini"] = {
                "status": "error", 
                "message": "Gemini AI недоступен"
            }
    except Exception as e:
        results["gemini"] = {
            "status": "error",
            "message": f"Ошибка Gemini: {str(e)}"
        }
    
    # Инициализация Embedding сервиса
    try:
        test_embedding = embedding_service.generate_embedding("test initialization")
        if test_embedding:
            results["embedding"] = {
                "status": "started",
                "message": f"Embedding сервис работает (размерность: {len(test_embedding)})"
            }
        else:
            results["embedding"] = {
                "status": "error",
                "message": "Не удалось сгенерировать тестовый эмбеддинг"
            }
    except Exception as e:
        results["embedding"] = {
            "status": "error",
            "message": f"Ошибка Embedding: {str(e)}"
        }
    
    # Инициализация памяти чата
    try:
        memory_stats = chat_memory.get_stats()
        results["chat_memory"] = {
            "status": "started",
            "message": f"Память чата работает, пользователей: {memory_stats.get('total_users', 0)}"
        }
    except Exception as e:
        results["chat_memory"] = {
            "status": "error",
            "message": f"Ошибка памяти: {str(e)}"
        }
    
    return {
        "action": "start_all",
        "timestamp": asyncio.get_event_loop().time(),
        "results": results,
        "success": all(r.get("status") == "started" for r in results.values())
    }


async def stop_all_services() -> Dict[str, Any]:
    """Остановка всех сервисов (симуляция)"""
    return {
        "action": "stop_all",
        "timestamp": asyncio.get_event_loop().time(),
        "message": "Сервисы работают в режиме веб-приложения, остановка через завершение процесса",
        "success": True
    }


async def restart_all_services() -> Dict[str, Any]:
    """Перезапуск всех сервисов"""
    logger.info("Перезапуск всех сервисов...")
    
    # Сначала "останавливаем"
    await stop_all_services()
    
    # Пауза
    await asyncio.sleep(1)
    
    # Затем запускаем
    return await start_all_services()