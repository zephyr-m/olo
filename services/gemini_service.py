"""Сервис для работы с Gemini AI"""
import logging
from typing import Optional, Dict, Any
import google.generativeai as genai
from config.settings import settings, MODEL_PRICING
from utils.helpers import calculate_cost, sanitize_log_input

logger = logging.getLogger(__name__)


class GeminiService:
    """Сервис для работы с Gemini AI"""
    
    def __init__(self):
        self._initialized = False
        self._initialize()
    
    def _initialize(self) -> bool:
        """Инициализация Gemini API"""
        if not settings.gemini_api_key or settings.gemini_api_key == 'your_gemini_api_key_here':
            logger.warning("GEMINI_API_KEY не настроен")
            return False
        
        try:
            genai.configure(api_key=settings.gemini_api_key)
            self._initialized = True
            logger.info("Gemini API подключен успешно")
            return True
        except Exception as e:
            logger.error(f"Ошибка подключения к Gemini: {sanitize_log_input(str(e))}")
            return False
    
    def is_available(self) -> bool:
        """Проверка доступности сервиса"""
        return self._initialized
    
    def get_model(self, model_name: str):
        """Создание модели Gemini"""
        if not self._initialized:
            return None
            
        if model_name not in MODEL_PRICING:
            logger.error(f"Неподдерживаемая модель: {sanitize_log_input(model_name)}")
            return None
        
        try:
            return genai.GenerativeModel(model_name)
        except Exception as e:
            logger.error(f"Ошибка создания модели {model_name}: {sanitize_log_input(str(e))}")
            return None
    
    def generate_response(self, prompt: str, model_name: str) -> Dict[str, Any]:
        """Генерация ответа от Gemini"""
        model = self.get_model(model_name)
        if not model:
            return {"success": False, "error": f"Модель {model_name} недоступна"}
        
        try:
            response = model.generate_content(prompt)
            usage = response.usage_metadata
            
            input_tokens = usage.prompt_token_count if usage else 0
            output_tokens = usage.candidates_token_count if usage else 0
            total_tokens = usage.total_token_count if usage else 0
            
            tokens_info = {
                "input": input_tokens,
                "output": output_tokens,
                "total": total_tokens,
                "model": model_name
            }
            
            cost_info = calculate_cost(input_tokens, output_tokens, model_name)
            
            logger.info(f"Gemini {model_name} ответ | Токены: {input_tokens}→{output_tokens} | Стоимость: ${cost_info['total_cost']}")
            
            return {
                "success": True,
                "response": response.text,
                "tokens": tokens_info,
                "cost": cost_info
            }
            
        except Exception as e:
            error_msg = f"Ошибка Gemini API: {sanitize_log_input(str(e))}"
            logger.error(error_msg)
            return {"success": False, "error": error_msg}


# Глобальный экземпляр
gemini_service = GeminiService()