#!/usr/bin/env python3
"""
Скрипт для настройки Gemini API ключа
"""

import os

def setup_gemini_key():
    print("🔑 Настройка Gemini API ключа")
    print("Получите бесплатный ключ на: https://makersuite.google.com/app/apikey")
    print()
    
    api_key = input("Введите ваш GEMINI_API_KEY: ").strip()
    
    if not api_key:
        print("❌ Ключ не введен")
        return
    
    # Читаем текущий .env
    env_path = ".env"
    lines = []
    
    if os.path.exists(env_path):
        with open(env_path, 'r') as f:
            lines = f.readlines()
    
    # Обновляем или добавляем ключ
    updated = False
    for i, line in enumerate(lines):
        if line.startswith('GEMINI_API_KEY='):
            lines[i] = f'GEMINI_API_KEY={api_key}\n'
            updated = True
            break
    
    if not updated:
        lines.append(f'GEMINI_API_KEY={api_key}\n')
    
    # Записываем обратно
    with open(env_path, 'w') as f:
        f.writelines(lines)
    
    print(f"✅ Ключ сохранен в {env_path}")
    print("🚀 Теперь перезапустите сервер для применения изменений")

if __name__ == "__main__":
    setup_gemini_key()