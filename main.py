"""Главный файл приложения"""
import logging
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from config.settings import settings
from database.connection import db_manager
from routers import chat, documents, health, embeddings

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Управление жизненным циклом приложения"""
    # Startup
    logger.info("Запуск приложения...")
    db_manager.connect()
    
    yield
    
    # Shutdown
    logger.info("Завершение работы приложения...")
    db_manager.disconnect()


app = FastAPI(
    title="Mobile RAG Server",
    description="Рефакторированная серверная часть для мобильного приложения с RAG системой",
    version="0.1.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # В продакшене указать конкретные домены
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключение роутеров
app.include_router(health.router)
app.include_router(chat.router)
app.include_router(documents.router)
app.include_router(embeddings.router)


if __name__ == "__main__":
    logger.info(f"Запуск сервера на {settings.host}:{settings.port}")
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=True
    )