"""
Система метрик для мониторинга
"""
import time
import functools
from typing import Dict, Any, Optional
from collections import defaultdict, deque
from threading import Lock
from dataclasses import dataclass, field
from datetime import datetime, timedelta


@dataclass
class MetricValue:
    """Значение метрики"""
    value: float
    timestamp: datetime
    labels: Dict[str, str] = field(default_factory=dict)


class MetricsCollector:
    """Сборщик метрик"""
    
    def __init__(self, max_history: int = 1000):
        self._counters: Dict[str, float] = defaultdict(float)
        self._gauges: Dict[str, float] = defaultdict(float)
        self._histograms: Dict[str, deque] = defaultdict(lambda: deque(maxlen=max_history))
        self._lock = Lock()
    
    def increment_counter(self, name: str, value: float = 1.0, labels: Dict[str, str] = None):
        """Увеличение счетчика"""
        with self._lock:
            key = self._make_key(name, labels)
            self._counters[key] += value
    
    def set_gauge(self, name: str, value: float, labels: Dict[str, str] = None):
        """Установка значения gauge"""
        with self._lock:
            key = self._make_key(name, labels)
            self._gauges[key] = value
    
    def record_histogram(self, name: str, value: float, labels: Dict[str, str] = None):
        """Запись значения в histogram"""
        with self._lock:
            key = self._make_key(name, labels)
            self._histograms[key].append(MetricValue(
                value=value,
                timestamp=datetime.utcnow(),
                labels=labels or {}
            ))
    
    def get_metrics(self) -> Dict[str, Any]:
        """Получение всех метрик"""
        with self._lock:
            metrics = {
                "counters": dict(self._counters),
                "gauges": dict(self._gauges),
                "histograms": {}
            }
            
            # Обрабатываем histograms
            for key, values in self._histograms.items():
                if values:
                    values_list = [v.value for v in values]
                    metrics["histograms"][key] = {
                        "count": len(values_list),
                        "sum": sum(values_list),
                        "avg": sum(values_list) / len(values_list),
                        "min": min(values_list),
                        "max": max(values_list),
                        "recent": values_list[-10:]  # Последние 10 значений
                    }
            
            return metrics
    
    def _make_key(self, name: str, labels: Dict[str, str] = None) -> str:
        """Создание ключа метрики с лейблами"""
        if not labels:
            return name
        
        label_str = ",".join(f"{k}={v}" for k, v in sorted(labels.items()))
        return f"{name}{{{label_str}}}"


class PerformanceTracker:
    """Трекер производительности"""
    
    def __init__(self, metrics: MetricsCollector):
        self.metrics = metrics
    
    def track_request(self, endpoint: str, method: str = "POST"):
        """Декоратор для отслеживания запросов"""
        def decorator(func):
            @functools.wraps(func)
            async def wrapper(*args, **kwargs):
                start_time = time.time()
                labels = {"endpoint": endpoint, "method": method}
                
                try:
                    result = await func(*args, **kwargs)
                    self.metrics.increment_counter("requests_total", labels={**labels, "status": "success"})
                    return result
                except Exception as e:
                    self.metrics.increment_counter("requests_total", labels={**labels, "status": "error"})
                    raise
                finally:
                    duration = (time.time() - start_time) * 1000  # в миллисекундах
                    self.metrics.record_histogram("request_duration_ms", duration, labels)
            
            return wrapper
        return decorator
    
    def track_ai_request(self, model: str):
        """Трекер для AI запросов"""
        def decorator(func):
            @functools.wraps(func)
            async def wrapper(*args, **kwargs):
                start_time = time.time()
                labels = {"model": model}
                
                try:
                    result = await func(*args, **kwargs)
                    
                    # Записываем метрики из результата
                    if isinstance(result, dict):
                        if "tokens" in result:
                            tokens = result["tokens"]
                            self.metrics.record_histogram("ai_tokens_input", tokens.get("input", 0), labels)
                            self.metrics.record_histogram("ai_tokens_output", tokens.get("output", 0), labels)
                        
                        if "cost" in result:
                            cost = result["cost"]
                            self.metrics.record_histogram("ai_cost_usd", cost.get("total_cost", 0), labels)
                    
                    self.metrics.increment_counter("ai_requests_total", labels={**labels, "status": "success"})
                    return result
                    
                except Exception as e:
                    self.metrics.increment_counter("ai_requests_total", labels={**labels, "status": "error"})
                    raise
                finally:
                    duration = (time.time() - start_time) * 1000
                    self.metrics.record_histogram("ai_request_duration_ms", duration, labels)
            
            return wrapper
        return decorator


# Глобальный сборщик метрик
metrics_collector = MetricsCollector()
performance_tracker = PerformanceTracker(metrics_collector)
