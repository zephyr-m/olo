"""
Роутер для безопасности - CSRF токены, валидация
"""
from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.security import HTTPBearer
from typing import Dict, Any
from utils.security import security
from core.logging import get_logger

router = APIRouter(prefix="/security", tags=["security"])
logger = get_logger(__name__)
security_scheme = HTTPBearer(auto_error=False)


@router.get("/csrf-token")
async def get_csrf_token(request: Request) -> Dict[str, str]:
    """Получение CSRF токена для защиты форм"""
    try:
        token = security.generate_csrf_token()
        
        # В реальном приложении токен сохраняется в сессии
        # Здесь для демо возвращаем напрямую
        logger.info("CSRF token generated", extra={
            "client_ip": request.client.host,
            "user_agent": request.headers.get("user-agent", "unknown")
        })
        
        return {"token": token}
        
    except Exception as e:
        logger.error("Failed to generate CSRF token", extra={"error": str(e)})
        raise HTTPException(status_code=500, detail="Не удалось сгенерировать CSRF токен")


@router.post("/validate-input")
async def validate_input(data: Dict[str, Any]) -> Dict[str, Any]:
    """Валидация и санитизация пользовательского ввода"""
    try:
        # Проверяем размер данных
        data_str = str(data)
        if not security.validate_input_length(data_str, max_length=50000):
            raise HTTPException(status_code=413, detail="Данные слишком большие")
        
        # Санитизируем данные
        sanitized_data = security.sanitize_dict(data)
        
        logger.info("Input validated and sanitized", extra={
            "original_size": len(data_str),
            "fields_count": len(data) if isinstance(data, dict) else 0
        })
        
        return {
            "status": "success",
            "sanitized_data": sanitized_data,
            "message": "Данные успешно валидированы и санитизированы"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Input validation failed", extra={"error": str(e)})
        raise HTTPException(status_code=400, detail="Ошибка валидации данных")


@router.get("/security-headers")
async def get_security_headers() -> Dict[str, str]:
    """Получение рекомендуемых заголовков безопасности"""
    return {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY", 
        "X-XSS-Protection": "1; mode=block",
        "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
        "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'",
        "Referrer-Policy": "strict-origin-when-cross-origin"
    }


@router.post("/report-security-issue")
async def report_security_issue(
    request: Request,
    report: Dict[str, Any]
) -> Dict[str, str]:
    """Endpoint для сообщения о проблемах безопасности"""
    try:
        # Санитизируем отчет
        safe_report = security.sanitize_dict(report)
        
        # Логируем проблему безопасности
        logger.warning("Security issue reported", extra={
            "client_ip": request.client.host,
            "report": safe_report,
            "timestamp": security.get_safe_timestamp().isoformat()
        })
        
        return {
            "status": "received",
            "message": "Отчет о проблеме безопасности получен и будет рассмотрен"
        }
        
    except Exception as e:
        logger.error("Failed to process security report", extra={"error": str(e)})
        raise HTTPException(status_code=500, detail="Ошибка обработки отчета")