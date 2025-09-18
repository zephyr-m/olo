#!/usr/bin/env python3
"""
Исправление для нормализации имен коллекций
"""

import re

def normalize_collection_name(name: str) -> str:
    """Нормализует имя коллекции для ArangoDB"""
    # Убираем пробелы и спецсимволы
    name = re.sub(r'[^a-zA-Z0-9_]', '_', name)
    # Убираем множественные подчеркивания
    name = re.sub(r'_+', '_', name)
    # Убираем подчеркивания в начале и конце
    name = name.strip('_')
    # Если имя пустое или начинается с цифры
    if not name or name[0].isdigit():
        name = 'collection_' + name
    return name[:64]  # ArangoDB лимит 64 символа

# Тест
if __name__ == "__main__":
    test_names = [
        "новая коллекция",
        "идеи проектов",
        "123test",
        "special!@#chars",
        "нормальное_имя"
    ]
    
    for name in test_names:
        normalized = normalize_collection_name(name)
        print(f"'{name}' -> '{normalized}'")