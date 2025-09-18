#!/usr/bin/env python3
"""
Mobile RAG Server v0.1.0 - Основная версия
Запуск рефакторированного приложения
"""

import sys
import os

# Добавляем текущую директорию в PYTHONPATH
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import app

if __name__ == "__main__":
    import uvicorn
    from config.settings import settings
    
    print("🚀 Запуск Mobile RAG Server v0.1.0")
    print(f"📍 Сервер: http://{settings.host}:{settings.port}")
    print(f"📚 Swagger UI: http://localhost:{settings.port}/docs")
    print("🔧 Рефакторированная архитектура с исправлениями безопасности")
    
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=False
    )