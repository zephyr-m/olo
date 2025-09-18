"""
Тесты системы мониторинга
"""
import pytest
import json
import time
from unittest.mock import Mock, patch
from core.logging import StructuredFormatter, LoggerAdapter, get_logger
from core.metrics import MetricsCollector, PerformanceTracker, MetricValue
from core.middleware import TracingMiddleware
import logging


class TestStructuredLogging:
    """Тесты структурированного логирования"""
    
    def test_structured_formatter(self):
        """Тест JSON форматтера"""
        formatter = StructuredFormatter()
        
        # Создаем log record
        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="test.py",
            lineno=10,
            msg="Test message",
            args=(),
            exc_info=None
        )
        record.funcName = "test_function"
        record.module = "test_module"
        
        # Форматируем
        formatted = formatter.format(record)
        
        # Парсим JSON
        log_data = json.loads(formatted)
        
        assert log_data["level"] == "INFO"
        assert log_data["logger"] == "test_logger"
        assert log_data["message"] == "Test message"
        assert log_data["module"] == "test_module"
        assert log_data["function"] == "test_function"
        assert log_data["line"] == 10
        assert "timestamp" in log_data
    
    def test_structured_formatter_with_extra(self):
        """Тест форматтера с дополнительными полями"""
        formatter = StructuredFormatter()
        
        record = logging.LogRecord(
            name="test_logger",
            level=logging.INFO,
            pathname="test.py",
            lineno=10,
            msg="Test message",
            args=(),
            exc_info=None
        )
        record.funcName = "test_function"
        record.module = "test_module"
        record.user_id = "user123"
        record.request_id = "req456"
        record.duration = 150.5
        
        formatted = formatter.format(record)
        log_data = json.loads(formatted)
        
        assert log_data["user_id"] == "user123"
        assert log_data["request_id"] == "req456"
        assert log_data["duration_ms"] == 150.5
    
    def test_logger_adapter(self):
        """Тест адаптера логгера"""
        base_logger = logging.getLogger("test")
        adapter = LoggerAdapter(base_logger, {"user_id": "user123"})
        
        # Проверяем что extra добавляется
        msg, kwargs = adapter.process("test message", {})
        assert kwargs["extra"]["user_id"] == "user123"
    
    def test_get_logger(self):
        """Тест получения логгера с контекстом"""
        logger = get_logger("test_module", user_id="user123", request_id="req456")
        
        assert isinstance(logger, LoggerAdapter)
        assert logger.extra["user_id"] == "user123"
        assert logger.extra["request_id"] == "req456"


class TestMetricsCollector:
    """Тесты сборщика метрик"""
    
    def test_counter_increment(self):
        """Тест счетчика"""
        collector = MetricsCollector()
        
        collector.increment_counter("test_counter", 1.0)
        collector.increment_counter("test_counter", 2.0)
        
        metrics = collector.get_metrics()
        assert metrics["counters"]["test_counter"] == 3.0
    
    def test_counter_with_labels(self):
        """Тест счетчика с лейблами"""
        collector = MetricsCollector()
        
        collector.increment_counter("requests", 1.0, {"method": "GET", "status": "200"})
        collector.increment_counter("requests", 1.0, {"method": "POST", "status": "200"})
        
        metrics = collector.get_metrics()
        assert "requests{method=GET,status=200}" in metrics["counters"]
        assert "requests{method=POST,status=200}" in metrics["counters"]
    
    def test_gauge_set(self):
        """Тест gauge метрики"""
        collector = MetricsCollector()
        
        collector.set_gauge("cpu_usage", 75.5)
        collector.set_gauge("cpu_usage", 80.0)  # Перезаписываем
        
        metrics = collector.get_metrics()
        assert metrics["gauges"]["cpu_usage"] == 80.0
    
    def test_histogram_record(self):
        """Тест histogram метрики"""
        collector = MetricsCollector()
        
        values = [10.0, 20.0, 30.0, 40.0, 50.0]
        for value in values:
            collector.record_histogram("response_time", value)
        
        metrics = collector.get_metrics()
        hist = metrics["histograms"]["response_time"]
        
        assert hist["count"] == 5
        assert hist["sum"] == 150.0
        assert hist["avg"] == 30.0
        assert hist["min"] == 10.0
        assert hist["max"] == 50.0
        assert len(hist["recent"]) == 5
    
    def test_make_key(self):
        """Тест создания ключей с лейблами"""
        collector = MetricsCollector()
        
        key1 = collector._make_key("metric_name")
        key2 = collector._make_key("metric_name", {"label1": "value1", "label2": "value2"})
        
        assert key1 == "metric_name"
        assert key2 == "metric_name{label1=value1,label2=value2}"


class TestPerformanceTracker:
    """Тесты трекера производительности"""
    
    @pytest.mark.asyncio
    async def test_track_request_success(self):
        """Тест трекинга успешного запроса"""
        collector = MetricsCollector()
        tracker = PerformanceTracker(collector)
        
        @tracker.track_request("/test", "GET")
        async def test_endpoint():
            await asyncio.sleep(0.01)  # Имитируем работу
            return {"status": "ok"}
        
        import asyncio
        result = await test_endpoint()
        
        assert result["status"] == "ok"
        
        metrics = collector.get_metrics()
        # Проверяем что метрики записались
        success_key = "requests_total{endpoint=/test,method=GET,status=success}"
        assert success_key in metrics["counters"]
        assert metrics["counters"][success_key] == 1.0
    
    @pytest.mark.asyncio
    async def test_track_request_error(self):
        """Тест трекинга запроса с ошибкой"""
        collector = MetricsCollector()
        tracker = PerformanceTracker(collector)
        
        @tracker.track_request("/test", "POST")
        async def failing_endpoint():
            raise ValueError("Test error")
        
        with pytest.raises(ValueError):
            await failing_endpoint()
        
        metrics = collector.get_metrics()
        error_key = "requests_total{endpoint=/test,method=POST,status=error}"
        assert error_key in metrics["counters"]
        assert metrics["counters"][error_key] == 1.0
    
    @pytest.mark.asyncio
    async def test_track_ai_request(self):
        """Тест трекинга AI запроса"""
        collector = MetricsCollector()
        tracker = PerformanceTracker(collector)
        
        @tracker.track_ai_request("gemini-2.5-flash")
        async def ai_endpoint():
            return {
                "response": "Test response",
                "tokens": {"input": 100, "output": 50},
                "cost": {"total_cost": 0.001}
            }
        
        result = await ai_endpoint()
        
        assert result["response"] == "Test response"
        
        metrics = collector.get_metrics()
        
        # Проверяем AI метрики
        success_key = "ai_requests_total{model=gemini-2.5-flash,status=success}"
        assert success_key in metrics["counters"]
        
        # Проверяем histogram метрики
        assert "ai_tokens_input{model=gemini-2.5-flash}" in metrics["histograms"]
        assert "ai_cost_usd{model=gemini-2.5-flash}" in metrics["histograms"]


class TestMetricValue:
    """Тесты значения метрики"""
    
    def test_metric_value_creation(self):
        """Тест создания значения метрики"""
        from datetime import datetime
        
        timestamp = datetime.utcnow()
        labels = {"service": "test"}
        
        metric = MetricValue(
            value=42.0,
            timestamp=timestamp,
            labels=labels
        )
        
        assert metric.value == 42.0
        assert metric.timestamp == timestamp
        assert metric.labels == labels
    
    def test_metric_value_default_labels(self):
        """Тест значения метрики с дефолтными лейблами"""
        from datetime import datetime
        
        metric = MetricValue(
            value=10.0,
            timestamp=datetime.utcnow()
        )
        
        assert metric.labels == {}