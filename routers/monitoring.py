"""
Роутеры для мониторинга и метрик
"""
from fastapi import APIRouter
from core.metrics import metrics_collector
from core.bootstrap import get_service_info
from database.connection import db_manager
import psutil
import time

router = APIRouter(tags=["monitoring"])


@router.get("/metrics")
async def get_metrics():
    """Получение всех метрик системы"""
    return {
        "timestamp": time.time(),
        "metrics": metrics_collector.get_metrics()
    }


@router.get("/system")
async def get_system_info():
    """Получение системной информации"""
    try:
        # Системные ресурсы
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # Информация о процессе
        process = psutil.Process()
        process_memory = process.memory_info()
        
        return {
            "system": {
                "cpu_percent": cpu_percent,
                "memory_total_gb": round(memory.total / (1024**3), 2),
                "memory_used_gb": round(memory.used / (1024**3), 2),
                "memory_percent": memory.percent,
                "disk_total_gb": round(disk.total / (1024**3), 2),
                "disk_used_gb": round(disk.used / (1024**3), 2),
                "disk_percent": round((disk.used / disk.total) * 100, 2)
            },
            "process": {
                "memory_rss_mb": round(process_memory.rss / (1024**2), 2),
                "memory_vms_mb": round(process_memory.vms / (1024**2), 2),
                "cpu_percent": process.cpu_percent(),
                "num_threads": process.num_threads(),
                "create_time": process.create_time()
            }
        }
    except Exception as e:
        return {"error": str(e)}


@router.get("/services")
async def get_services_status():
    """Получение статуса всех сервисов"""
    try:
        # DI контейнер
        services_info = get_service_info()
        
        # База данных
        db_status = "healthy"
        db_info = {}
        try:
            db = db_manager.get_database()
            if db:
                db_info = {
                    "connected": True,
                    "collections": len(db.collections())
                }
            else:
                db_status = "offline"
                db_info = {"connected": False}
        except Exception as e:
            db_status = "error"
            db_info = {"error": str(e)}
        
        return {
            "dependency_injection": services_info,
            "database": {
                "status": db_status,
                **db_info
            }
        }
    except Exception as e:
        return {"error": str(e)}


@router.get("/performance")
async def get_performance_stats():
    """Получение статистики производительности"""
    try:
        metrics = metrics_collector.get_metrics()
        
        # Анализируем метрики
        stats = {
            "requests": {
                "total": sum(v for k, v in metrics["counters"].items() if "requests_total" in k),
                "errors": sum(v for k, v in metrics["counters"].items() if "errors_total" in k)
            },
            "response_times": {},
            "ai_usage": {}
        }
        
        # Время ответа
        for key, hist in metrics["histograms"].items():
            if "duration_ms" in key:
                stats["response_times"][key] = {
                    "avg_ms": round(hist["avg"], 2),
                    "min_ms": round(hist["min"], 2),
                    "max_ms": round(hist["max"], 2),
                    "count": hist["count"]
                }
        
        # AI использование
        for key, hist in metrics["histograms"].items():
            if "ai_" in key:
                stats["ai_usage"][key] = {
                    "total": round(hist["sum"], 4),
                    "avg": round(hist["avg"], 4),
                    "count": hist["count"]
                }
        
        return stats
    except Exception as e:
        return {"error": str(e)}


@router.post("/metrics/reset")
async def reset_metrics():
    """Сброс всех метрик"""
    try:
        # Создаем новый сборщик метрик
        global metrics_collector
        from core.metrics import MetricsCollector
        metrics_collector = MetricsCollector()
        
        return {"status": "success", "message": "Metrics reset"}
    except Exception as e:
        return {"status": "error", "error": str(e)}