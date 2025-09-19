# Mobile RAG Server v0.1.0 🚀

Полнофункциональная серверная часть для мобильного приложения с RAG системой на базе **реальной интеграции** с векторными базами данных.

## 📁 Структура проекта (ОБНОВЛЕНА!)

```
mobile-gemini-rag-app/
├── 📁 config/              # Конфигурация приложения
├── 📁 core/                # Основная архитектура (DI, сервисный слой)
├── 📁 database/            # Работа с базами данных
├── 📁 models/              # Pydantic модели данных
├── 📁 routers/             # FastAPI роутеры
├── 📁 services/            # Бизнес-логика сервисов
├── 📁 utils/               # Вспомогательные утилиты
├── 📁 templates/           # HTML шаблоны интерфейсов
├── 📁 static/              # CSS, JS, статические файлы
├── 📁 scripts/             # Утилиты и инструменты
├── 📁 servers/             # Дополнительные серверы (MCP, WebSocket)
├── 📁 deployment/          # Docker, конфигурации развертывания
├── 📁 tests/               # Все тесты
└── 📁 docs/                # Документация и отчеты
    ├── architecture/       # Архитектурные решения
    ├── reports/            # Отчеты по производительности
    └── guides/             # Руководства пользователя
```

## ✨ Что реализовано

### 🎯 Полноценный RAG
- ✅ **ChromaDB векторная база** - семантический поиск (768-мерные эмбеддинги)
- ✅ **ArangoDB поддержка** (временно отключена, настраивается флагом)
- ✅ **Автосохранение диалогов** в векторную БД
- ✅ **История чатов** и статистика запросов
- ✅ **Контекстные ответы** с указанием источников

### 🏗️ Современная архитектура
- ✅ **Dependency Injection** с собственным DI контейнером
- ✅ **Clean Architecture** - слои с четким разделением ответственности
- ✅ **SOLID принципы** - интерфейсы, адаптеры, сервисный слой
- ✅ **Структурированное логирование** с метриками
- ✅ **Comprehensive тестирование** - unit, API, интеграционные

### � Быстрый запуск

```bash
# Основной сервер
python3 app.py

# Тестирование
./test                    # Через символическую ссылку
python3 scripts/run_tests.py  # Напрямую

# Docker развертывание
cd deployment/
docker-compose up
```

### 🌐 Доступные интерфейсы

После запуска:
- **🏠 Главная:** http://localhost:8004/ → `templates/index.html`
- **💬 Мессенджер:** http://localhost:8004/messenger → `templates/messenger.html`  
- **🧪 Тестирование:** http://localhost:8004/test → `templates/test_messenger.html`
- **📚 Swagger API:** http://localhost:8004/docs
- **🔧 Health Check:** http://localhost:8004/health

### 📊 API Endpoints
- `GET /health` - статус всех сервисов
- `POST /chat` - RAG чат с автосохранением
- `POST /documents` - создание документов
- `GET /documents` - список документов с пагинацией
- `POST /embeddings/generate` - генерация эмбеддингов

### 🔧 Утилиты в scripts/
- `setup_gemini.py` - настройка Gemini API
- `fix_collection_names.py` - исправление имен коллекций
- `model_selector.py` - выбор AI модели
- `web_search.py` - веб-поиск функции
- `run_tests.py` - запуск всех тестов

### 📖 Документация в docs/
- `architecture/` - архитектурные отчеты и рефакторинг
- `reports/` - производительность, мониторинг, безопасность  
- `guides/` - руководства по использованию

## 🔧 Конфигурация

Основные настройки в `.env`:
```bash
DISABLE_ARANGODB=true     # Временно отключить ArangoDB
GEMINI_API_KEY=your_key   # API ключ Google Gemini
HOST=0.0.0.0
PORT=8004
```

Дополнительные конфигурации в `config/env/`.

## 🧪 Тестирование

```bash
# Быстрый запуск всех тестов
./test

# Отдельные типы тестов  
python3 -m pytest tests/test_api.py         # API тесты
python3 -m pytest tests/test_services.py    # Unit тесты сервисов
python3 -m pytest tests/test_integration.py # Интеграционные тесты
```

## 🎯 Текущее состояние
- **Архитектура**: зрелая, следует Clean Architecture
- **Тестирование**: комплексное покрытие
- **БД**: ChromaDB работает, ArangoDB отключена (флаг)
- **API**: полностью функциональное
- **Структура**: организованная и расширяемая

**Mobile RAG Server v0.1.0 готов к разработке и тестированию!** 🎉
