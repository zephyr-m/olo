"""Конфигурация приложения"""
import os
from typing import Dict, Any
from pydantic import BaseSettings


class Settings(BaseSettings):
    # Database
    arangodb_url: str = "http://localhost:8529"
    arangodb_database: str = "mobile_rag"
    arangodb_username: str = "root"
    arangodb_password: str = "rootpassword123"
    
    # Gemini
    gemini_api_key: str = ""
    
    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    
    # Chat
    chat_history_limit: int = 15
    document_search_limit: int = 3
    cleanup_days: int = 7
    
    class Config:
        env_file = ".env"
        env_prefix = ""


# Константы
MODEL_PRICING: Dict[str, Dict[str, Any]] = {
    "gemini-2.5-flash": {"input": 0.30, "output": 2.50, "name": "Gemini 2.5 Flash"},
    "gemini-2.5-pro": {"input": 1.25, "output": 10.00, "name": "Gemini 2.5 Pro"},
    "gemini-2.0-flash": {"input": 0.10, "output": 0.40, "name": "Gemini 2.0 Flash"},
    "gemini-2.0-flash-lite": {"input": 0.075, "output": 0.30, "name": "Gemini 2.0 Flash Lite"}
}

COLLECTION_NAME_MAX_LENGTH = 64

settings = Settings()