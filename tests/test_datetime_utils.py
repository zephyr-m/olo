"""
Тесты утилит для работы с датой и временем
"""
import pytest
from datetime import datetime, timezone
from utils.datetime_utils import get_utc_now, format_datetime, parse_datetime


class TestDateTimeUtils:
    """Тесты утилит datetime"""
    
    def test_get_utc_now(self):
        """Тест получения текущего времени UTC"""
        now = get_utc_now()
        
        assert isinstance(now, datetime)
        assert now.tzinfo is not None
        assert now.tzinfo == timezone.utc
    
    def test_format_datetime_with_tz(self):
        """Тест форматирования datetime с timezone"""
        dt = datetime(2023, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        formatted = format_datetime(dt)
        
        assert isinstance(formatted, str)
        assert "2023-01-01T12:00:00" in formatted
        assert "+00:00" in formatted
    
    def test_format_datetime_naive(self):
        """Тест форматирования naive datetime"""
        dt = datetime(2023, 1, 1, 12, 0, 0)
        formatted = format_datetime(dt)
        
        assert isinstance(formatted, str)
        assert "2023-01-01T12:00:00" in formatted
    
    def test_parse_datetime_iso(self):
        """Тест парсинга ISO datetime"""
        dt_str = "2023-01-01T12:00:00+00:00"
        parsed = parse_datetime(dt_str)
        
        assert isinstance(parsed, datetime)
        assert parsed.year == 2023
        assert parsed.month == 1
        assert parsed.day == 1
        assert parsed.hour == 12
        assert parsed.tzinfo is not None
    
    def test_parse_datetime_z_suffix(self):
        """Тест парсинга datetime с Z суффиксом"""
        dt_str = "2023-01-01T12:00:00Z"
        parsed = parse_datetime(dt_str)
        
        assert isinstance(parsed, datetime)
        assert parsed.tzinfo is not None
    
    def test_parse_datetime_naive(self):
        """Тест парсинга naive datetime"""
        dt_str = "2023-01-01T12:00:00"
        parsed = parse_datetime(dt_str)
        
        assert isinstance(parsed, datetime)
        assert parsed.tzinfo is not None
    
    def test_roundtrip(self):
        """Тест roundtrip форматирования и парсинга"""
        original = get_utc_now()
        formatted = format_datetime(original)
        parsed = parse_datetime(formatted)
        
        # Проверяем, что время примерно одинаковое (с точностью до микросекунд)
        assert abs((original - parsed).total_seconds()) < 1