# WARP.md

Этот файл содержит руководство для WARP (warp.dev) при работе с кодом в данном репозитории.

## Обзор проекта

Мобильный RAG сервер MVP v0.0.1 - серверная часть для мобильного приложения с RAG системой на базе Gemini AI и ArangoDB. Проект находится в стадии раннего MVP с заглушками для основного функционала.

**Основные технологии:**
- **AI**: Google Gemini API
- **База данных**: ArangoDB с поддержкой MCP (Model Context Protocol)
- **Сервер**: Python/FastAPI
- **RAG**: Векторный поиск + Gemini
- **MCP**: Model Context Protocol для автоматического администрирования БД

📋 **Подробная информация о сервисах**: см. файл [SERVICES.md](./SERVICES.md)

## Команды разработки

### 🚀 Docker развёртывание (рекомендуемый способ)

**Запуск в одну команду:**
```bash
# Быстрый запуск всего стека
make setup && make up
```

**Пошаговый запуск:**
```bash
# 1. Настройка окружения (создание .env файла)
make setup

# 2. Отредактируйте .env и добавьте ваш GEMINI_API_KEY
vim .env  # или любой другой редактор

# 3. Запуск всех сервисов (ArangoDB + FastAPI)
make up
```

**Управление сервисами:**
```bash
# Просмотр логов
make logs

# Остановка сервисов
make down

# Перезапуск
make restart

# Полная очистка
make clean

# Тестирование API
make test
```

**Прямые Docker Compose команды:**
```bash
# Запуск в фоновом режиме
docker-compose up -d

# Просмотр статуса
docker-compose ps

# Остановка
docker-compose down
```

### 🔧 Локальная разработка (без Docker)

```bash
# Создание виртуального окружения
python -m venv venv
source venv/bin/activate  # Linux/macOS
# или: venv\Scripts\activate  # Windows

# Установка зависимостей
pip install -r requirements.txt

# Настройка переменных окружения
cp .env.example .env
# Добавьте ваши API ключи и настройки ArangoDB в .env

# Запуск сервера разработки
python app.py
# Сервер запустится на http://0.0.0.0:8000 по умолчанию

# Альтернативный запуск через uvicorn
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

### Тестирование
```bash
# Запуск тестов (когда будут реализованы)
pytest

# Запуск тестов с поддержкой async
pytest -v --tb=short

# Тест проверки работы сервера
curl http://localhost:8000/health
```

### Тестирование API
```bash
# Тест chat endpoint
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{"message": "Привет", "user_id": "test_user"}'

# Тест документов endpoint
curl -X POST "http://localhost:8000/documents" \
  -H "Content-Type: application/json" \
  -d '{"content": "Содержимое документа", "title": "Тестовый документ"}'
```

## Архитектура

### Монолитная архитектура (стадия MVP)
Текущая реализация использует монолитную структуру в одном файле (`app.py`), подходящую для MVP. Включает:

- Настройка FastAPI приложения с CORS middleware
- Три основных API endpoint: `/health`, `/chat`, `/documents`
- Pydantic модели для валидации запросов/ответов
- Заглушки с обширными TODO комментариями

### Docker архитектура (продакшен-готовое развёртывание)
Проект полностью контейнеризован с Docker Compose, что обеспечивает:

**📦 Микросервисы:**
- `arangodb` - ArangoDB 3.11.0 с автоинициализацией RAG схемы
- `rag-server` - FastAPI приложение на Python 3.11

**🌐 Сеть и порты:**
- FastAPI: `http://localhost:8000` - REST API
- ArangoDB: `http://localhost:8529` - Web UI (логин: root/rootpassword123)
- Внутренняя сеть `rag-network` для связи сервисов

**💾 Постоянное хранение:**
- `arangodb_data` - данные базы данных
- `arangodb_apps` - приложения ArangoDB
- `arango-init/` - скрипты автоинициализации RAG структуры

**⚙️ Автоинициализация ArangoDB:**
- Создание базы `mobile_rag`
- Коллекции: `documents`, `chat_sessions`, `embeddings`, `mcp_logs`
- Индексы для fulltext и векторного поиска
- Тестовые данные для проверки

### Планируемые интеграции
Кодовая база готова для будущей интеграции с:

1. **Google Gemini API** - Для AI-ответов (сейчас заглушка)
2. **ArangoDB** - УЖЕ НАСТРОЕНА через Docker с RAG-схемой
3. **MCP (Model Context Protocol)** - Для автоматического администрирования БД (заглушка)

### API Endpoints
- `GET /health` - Проверка работы сервера со статусом сервисов
- `POST /chat` - Основной RAG интерфейс чата (ChatRequest → ChatResponse)
- `POST /documents` - Загрузка документов в базу знаний
- `GET /mcp/status` - Статус MCP соединения и возможности

## Заметки по разработке

### Текущее состояние (MVP v0.0.1)
- Весь основной функционал использует mock/заглушки
- Обширные TODO комментарии указывают на планируемую реализацию
- Структура сервера готова для интеграции, но внешние сервисы не подключены

### Переменные окружения
Необходимые переменные окружения (см. `.env.example`):
- `GEMINI_API_KEY` - API ключ Google Gemini AI
- `ARANGODB_URL`, `ARANGODB_USERNAME`, `ARANGODB_PASSWORD` - подключение к ArangoDB
- `MCP_ENABLED`, `MCP_HOST`, `MCP_PORT` - настройки Model Context Protocol

### Ключевые области реализации
При работе с этой кодовой базой сосредоточьтесь на основных областях реализации:

1. **Интеграция Gemini AI** - Замена echo-ответов в `/chat` endpoint
2. **Подключение ArangoDB** - Реализация векторного хранения и поиска
3. **MCP Протокол** - Добавление автоматического администрирования БД
4. **Векторные эмбеддинги** - Реализация эмбеддинга документов и поиска похожести
5. **Обработка ошибок** - Улучшение обработки исключений

### Паттерны структуры кода
- Использует FastAPI с async/await паттернами
- Pydantic модели для валидации типов
- Структурированное логирование с Python logging модулем
- Конфигурация на основе переменных окружения с python-dotenv
- CORS включен для доступа мобильного приложения

### Стратегия тестирования
- pytest включен в requirements для будущей разработки тестов
- pytest-asyncio для тестирования async endpoints
- Health endpoint обеспечивает проверку статуса сервисов
- Рассмотрите добавление интеграционных тестов для подключений внешних сервисов
