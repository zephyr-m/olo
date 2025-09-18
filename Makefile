# Mobile RAG Server - Makefile

.PHONY: test test-unit test-api test-integration coverage install-test clean

# Установка тестовых зависимостей
install-test:
	pip install -r requirements-test.txt

# Запуск всех тестов
test:
	python run_tests.py

# Unit тесты
test-unit:
	pytest tests/test_services.py tests/test_utils.py tests/test_database.py -v

# API тесты
test-api:
	pytest tests/test_api.py -v

# Интеграционные тесты
test-integration:
	pytest tests/test_integration.py -v -s

# Покрытие кода
coverage:
	pytest --cov=. --cov-report=html --cov-report=term

# Быстрые тесты (без интеграционных)
test-fast:
	pytest tests/test_services.py tests/test_utils.py tests/test_database.py tests/test_api.py -v

# Очистка
clean:
	rm -rf htmlcov/
	rm -rf .pytest_cache/
	rm -rf __pycache__/
	find . -name "*.pyc" -delete
	find . -name "__pycache__" -type d -exec rm -rf {} +

# Запуск сервера для тестов
run-test-server:
	python3 app.py &

# Остановка тестового сервера
stop-test-server:
	pkill -f "python3 app.py"