.PHONY: help build up down restart logs clean setup test

# Помощь
help:
	@echo "Доступные команды:"
	@echo "  setup   - Первоначальная настройка (копирование .env файла)"
	@echo "  build   - Сборка Docker образов"
	@echo "  up      - Запуск всех сервисов"
	@echo "  down    - Остановка всех сервисов"
	@echo "  restart - Перезапуск всех сервисов"
	@echo "  logs    - Просмотр логов"
	@echo "  clean   - Удаление всех контейнеров и томов"
	@echo "  test    - Тестирование API"
	@echo ""
	@echo "Быстрый запуск:"
	@echo "  make setup && make up"
	@echo ""
	@echo "📋 Адреса и доступы:"
	@echo "  FastAPI: http://localhost:8000"
	@echo "  ArangoDB: http://localhost:8529"
	@echo "  Подробно: см. файл SERVICES.md"

# Первоначальная настройка
setup:
	@echo "Настройка окружения..."
	@if [ ! -f .env ]; then \
		cp .env.docker .env; \
		echo "Файл .env создан из .env.docker"; \
		echo "ВНИМАНИЕ: Отредактируйте .env и добавьте ваш GEMINI_API_KEY!"; \
	else \
		echo "Файл .env уже существует"; \
	fi

# Сборка образов
build:
	@echo "Сборка Docker образов..."
	docker-compose build --no-cache

# Запуск всех сервисов
up:
	@echo "Запуск сервисов..."
	docker-compose up -d
	@echo "Сервисы запущены!"
	@echo "FastAPI: http://localhost:8000"
	@echo "ArangoDB Web UI: http://localhost:8529"
	@echo "ArangoDB логин: root / rootpassword123"

# Остановка сервисов
down:
	@echo "Остановка сервисов..."
	docker-compose down

# Перезапуск сервисов
restart: down up

# Просмотр логов
logs:
	docker-compose logs -f

# Очистка (удаление контейнеров и томов)
clean:
	@echo "Удаление контейнеров и томов..."
	docker-compose down -v --remove-orphans
	docker system prune -f

# Тестирование API
test:
	@echo "Тестирование API..."
	@echo "1. Проверка здоровья сервера:"
	curl -s http://localhost:8000/health | python3 -m json.tool
	@echo ""
	@echo "2. Тест chat endpoint:"
	curl -s -X POST "http://localhost:8000/chat" \
		-H "Content-Type: application/json" \
		-d '{"message": "Привет", "user_id": "test_user"}' | python3 -m json.tool
	@echo ""
	@echo "3. Тест добавления документа:"
	curl -s -X POST "http://localhost:8000/documents" \
		-H "Content-Type: application/json" \
		-d '{"content": "Тестовый документ", "title": "Тест"}' | python3 -m json.tool