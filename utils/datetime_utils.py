"""
Утилиты для работы с датой и временем
"""
from datetime import datetime
from config.settings import settings


def get_utc_now() -> datetime:
    """Получить текущее время в UTC с timezone awareness"""
    return datetime.now(settings.timezone)


def format_datetime(dt: datetime) -> str:
    """Форматировать datetime в ISO строку"""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=settings.timezone)
    return dt.isoformat()


def parse_datetime(dt_str: str) -> datetime:
    """Парсинг datetime из ISO строки"""
    dt = datetime.fromisoformat(dt_str.replace('Z', '+00:00'))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=settings.timezone)
    return dt