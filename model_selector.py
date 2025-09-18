#!/usr/bin/env python3
"""
Селектор моделей и подсчет токенов
"""

import google.generativeai as genai
import logging

logger = logging.getLogger(__name__)

# Модели и их цены
MODEL_PRICING = {
    "gemini-2.5-flash": {"input": 0.30, "output": 2.50, "name": "Gemini 2.5 Flash"},
    "gemini-2.5-pro": {"input": 1.25, "output": 10.00, "name": "Gemini 2.5 Pro"},
    "gemini-2.0-flash": {"input": 0.10, "output": 0.40, "name": "Gemini 2.0 Flash"},
    "gemini-2.0-flash-lite": {"input": 0.075, "output": 0.30, "name": "Gemini 2.0 Flash Lite"}
}

def get_gemini_model(model_name: str):
    """Создает модель Gemini по имени"""
    try:
        return genai.GenerativeModel(model_name)
    except Exception as e:
        logger.error(f"Ошибка создания модели {model_name}: {e}")
        return None

def calculate_cost(input_tokens: int, output_tokens: int, model_name: str) -> dict:
    """Подсчет стоимости запроса"""
    if model_name not in MODEL_PRICING:
        return {"input_cost": 0, "output_cost": 0, "total_cost": 0}
    
    pricing = MODEL_PRICING[model_name]
    input_cost = (input_tokens / 1000000) * pricing["input"]
    output_cost = (output_tokens / 1000000) * pricing["output"]
    
    return {
        "input_cost": round(input_cost, 6),
        "output_cost": round(output_cost, 6),
        "total_cost": round(input_cost + output_cost, 6),
        "model_name": pricing["name"]
    }

def get_available_models():
    """Возвращает список доступных моделей"""
    return [
        {"id": "gemini-2.5-flash", "name": "Gemini 2.5 Flash", "price": "$0.30/$2.50"},
        {"id": "gemini-2.5-pro", "name": "Gemini 2.5 Pro", "price": "$1.25/$10.00"},
        {"id": "gemini-2.0-flash", "name": "Gemini 2.0 Flash", "price": "$0.10/$0.40"},
        {"id": "gemini-2.0-flash-lite", "name": "Gemini 2.0 Flash Lite", "price": "$0.075/$0.30"}
    ]