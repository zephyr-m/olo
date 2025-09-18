#!/usr/bin/env python3
"""
Скрипт для создания индексов производительности
"""
import sys
import os

# Добавляем корневую директорию в путь
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.indexes import index_manager
from utils.cache import cache
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    """Основная функция инициализации"""
    print("🚀 Инициализация индексов производительности...")
    
    try:
        # Создание индексов
        results = index_manager.create_performance_indexes()
        
        print("\n📊 Результаты создания индексов:")
        for index_name, success in results.items():
            status = "✅ Создан" if success else "❌ Ошибка"
            print(f"  {index_name}: {status}")
        
        # Статистика индексов
        stats = index_manager.get_index_stats()
        if stats:
            print("\n📈 Статистика индексов:")
            for collection, info in stats.items():
                print(f"  {collection}: {info['count']} индексов ({', '.join(info['types'])})")
        
        # Очистка кэша
        cache.clear()
        print("\n🧹 Кэш очищен")
        
        print("\n✅ Инициализация завершена успешно!")
        
    except Exception as e:
        logger.error(f"Ошибка инициализации: {e}")
        print(f"\n❌ Ошибка: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()