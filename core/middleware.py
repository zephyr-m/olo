"""
Middleware для трассировки и мониторинга
"""
import time
import uuid
from typing import Callable
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from core.logging import get_logger
from core.metrics import metrics_collector


class TracingMiddleware(BaseHTTPMiddleware):
    """Middleware для трассировки запросов"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Генерируем request_id
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        
        # Создаем logger с контекстом
        logger = get_logger(__name__, request_id=request_id)
        
        start_time = time.time()
        
        # Логируем начало запроса
        logger.info(
            f"Request started: {request.method} {request.url.path}",
            extra={
                "method": request.method,
                "path": request.url.path,
                "query_params": str(request.query_params),
                "client_ip": request.client.host if request.client else None
            }
        )
        
        try:
            # Выполняем запрос
            response = await call_next(request)
            
            # Вычисляем время выполнения
            duration = (time.time() - start_time) * 1000
            
            # Записываем метрики
            labels = {
                "method": request.method,
                "endpoint": request.url.path,
                "status_code": str(response.status_code)
            }
            
            metrics_collector.increment_counter("http_requests_total", labels=labels)
            metrics_collector.record_histogram("http_request_duration_ms", duration, labels)
            
            # Логируем завершение запроса
            logger.info(
                f"Request completed: {response.status_code}",
                extra={
                    "status_code": response.status_code,
                    "duration": duration
                }
            )
            
            # Добавляем заголовки
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Response-Time"] = f"{duration:.2f}ms"
            
            return response
            
        except Exception as e:
            # Вычисляем время выполнения
            duration = (time.time() - start_time) * 1000
            
            # Записываем метрики ошибки
            labels = {
                "method": request.method,
                "endpoint": request.url.path,
                "status_code": "500"
            }
            
            metrics_collector.increment_counter("http_requests_total", labels=labels)
            metrics_collector.increment_counter("http_errors_total", labels=labels)
            
            # Логируем ошибку
            logger.error(
                f"Request failed: {str(e)}",
                extra={
                    "error": str(e),
                    "duration": duration
                },
                exc_info=True
            )
            
            # Возвращаем JSON ошибку
            return JSONResponse(
                status_code=500,
                content={
                    "error": "Internal Server Error",
                    "request_id": request_id
                },
                headers={
                    "X-Request-ID": request_id,
                    "X-Response-Time": f"{duration:.2f}ms"
                }
            )


class MetricsMiddleware(BaseHTTPMiddleware):
    """Middleware для сбора системных метрик"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Обновляем системные метрики
        import psutil
        
        # CPU и память
        metrics_collector.set_gauge("system_cpu_percent", psutil.cpu_percent())
        metrics_collector.set_gauge("system_memory_percent", psutil.virtual_memory().percent)
        
        # Активные соединения
        metrics_collector.set_gauge("active_connections", len(psutil.net_connections()))
        
        return await call_next(request)