"""Главный файл приложения"""
import logging
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

from config.settings import settings
from database.connection import db_manager
from core.bootstrap import bootstrap_services
from core.logging import setup_logging
from core.middleware import TracingMiddleware, MetricsMiddleware
from routers import chat, documents, health, embeddings, monitoring, security, system
from servers.websocket_server import router as websocket_router  # ✅ Включили WebSocket!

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
    setup_logging()
    logger.info("Запуск приложения...")
    db_manager.connect()
    bootstrap_services()
    logger.info("DI контейнер инициализирован")
    logger.info("Структурированное логирование настроено")
    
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

# Middleware
app.add_middleware(TracingMiddleware)
app.add_middleware(MetricsMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # В продакшене указать конкретные домены
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключение роутеров
app.include_router(health.router)
app.include_router(security.router)
app.include_router(chat.router)
app.include_router(documents.router)
app.include_router(embeddings.router)
app.include_router(monitoring.router)
app.include_router(system.router)  # ✅ Система управления!
app.include_router(websocket_router)  # ✅ Подключили WebSocket!

# Статические файлы
app.mount("/static", StaticFiles(directory="static"), name="static")

# Шаблоны (для отладки)
from fastapi.responses import FileResponse

@app.get("/")
async def root():
    return FileResponse("templates/index.html")

@app.get("/dashboard")  
async def dashboard():
    return FileResponse("templates/index.html")

@app.get("/messenger")
async def messenger():
    return FileResponse("templates/messenger.html")

@app.get("/test")
async def test():
    return FileResponse("templates/test_messenger.html")

@app.get("/live-chat")  
async def live_chat():
    return FileResponse("templates/live_chat.html")


if __name__ == "__main__":
    logger.info(f"Запуск сервера на {settings.host}:{settings.port}")
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=True
    )