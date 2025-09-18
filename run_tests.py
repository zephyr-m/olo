#!/usr/bin/env python3
"""Скрипт для запуска всех тестов"""
import subprocess
import sys
import os


def run_command(cmd, description):
    """Запуск команды с описанием"""
    print(f"\n🧪 {description}")
    print("=" * 50)
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(result.stderr)
    
    return result.returncode == 0


def main():
    """Основная функция"""
    print("🚀 Запуск полного тестирования Mobile RAG Server")
    
    # Установка зависимостей
    if not run_command("pip install -r requirements-test.txt", "Установка тестовых зависимостей"):
        print("❌ Ошибка установки зависимостей")
        return False
    
    # Unit тесты
    if not run_command("pytest tests/test_services.py tests/test_utils.py tests/test_database.py -v", "Unit тесты"):
        print("❌ Unit тесты провалены")
        return False
    
    # API тесты
    if not run_command("pytest tests/test_api.py -v", "API тесты"):
        print("❌ API тесты провалены")
        return False
    
    # Интеграционные тесты
    if not run_command("pytest tests/test_integration.py -v -s", "Интеграционные тесты"):
        print("❌ Интеграционные тесты провалены")
        return False
    
    # Покрытие кода
    if not run_command("pytest --cov=. --cov-report=html --cov-report=term", "Анализ покрытия кода"):
        print("❌ Ошибка анализа покрытия")
        return False
    
    print("\n✅ Все тесты пройдены успешно!")
    print("📊 Отчет о покрытии: htmlcov/index.html")
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)