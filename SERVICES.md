# Сервисы и доступы

Этот файл содержит основную информацию по адресам, портам и доступам ко всем сервисам проекта Mobile RAG Server.

## 🌐 Адреса сервисов

### FastAPI приложение
- **URL**: http://localhost:8000
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health
- **Статус**: Основное API приложение

### ArangoDB
- **Web UI**: http://localhost:8529
- **API URL**: http://localhost:8529/_api/
- **Статус**: База данных для RAG системы

## 🔐 Учетные данные

### ArangoDB (Development)
- **Пользователь**: `root`
- **Пароль**: `rootpassword123`
- **База данных**: `mobile_rag`

### ArangoDB (Пользователь приложения)
- **Пользователь**: `mobile_rag_user`
- **Пароль**: `mobile_rag_password`
- **База данных**: `mobile_rag`
- **Права**: Read/Write

## 📡 API Endpoints

### Основные endpoints
```
GET  /health                 - Проверка работы сервера
POST /chat                   - RAG чат интерфейс
POST /documents              - Загрузка документов
GET  /mcp/status             - Статус MCP соединения
```

### Тестовые команды
```bash
# Health check
curl http://localhost:8000/health

# Тест чата
curl -X POST "http://localhost:8000/chat" \
  -H "Content-Type: application/json" \
  -d '{"message": "Привет", "user_id": "test_user"}'

# Загрузка документа
curl -X POST "http://localhost:8000/documents" \
  -H "Content-Type: application/json" \
  -d '{"content": "Тестовый документ", "title": "Тест"}'
```

## 💾 База данных

### Коллекции ArangoDB
- **documents** - Основные документы для RAG
- **embeddings** - Векторные представления документов
- **chat_sessions** - История чатов пользователей
- **mcp_logs** - Логи Model Context Protocol

### Индексы
- **documents**: fulltext индекс на `title`, `content`
- **documents**: persistent индекс на `embedding_vector`
- **chat_sessions**: persistent индекс на `user_id`, `created_at`
- **embeddings**: persistent индекс на `document_id`
- **mcp_logs**: persistent индекс на `timestamp`

## 🐳 Docker контейнеры

### Запущенные контейнеры
- **mobile-rag-arangodb** - ArangoDB сервер
- **mobile-rag-server** - FastAPI приложение

### Порты
- **8000** - FastAPI (host:container)
- **8529** - ArangoDB (host:container)

### Тома (volumes)
- **arangodb_data** - Данные ArangoDB
- **arangodb_apps** - Приложения ArangoDB

## 🔧 Переменные окружения

### Обязательные
- `GEMINI_API_KEY` - API ключ Google Gemini (ТРЕБУЕТ ЗАПОЛНЕНИЯ!)

### База данных
- `ARANGODB_URL=http://arangodb:8529`
- `ARANGODB_USERNAME=root`
- `ARANGODB_PASSWORD=rootpassword123`
- `ARANGODB_DATABASE=mobile_rag`

### Сервер
- `HOST=0.0.0.0`
- `PORT=8000`
- `DEBUG=true`

### MCP Protocol
- `MCP_ENABLED=true`
- `MCP_HOST=localhost`
- `MCP_PORT=3001`

## 📝 Логи и отладка

### Просмотр логов
```bash
# Все сервисы
make logs

# Отдельные контейнеры
docker logs mobile-rag-server
docker logs mobile-rag-arangodb
```

### Подключение к контейнерам
```bash
# FastAPI контейнер
docker exec -it mobile-rag-server bash

# ArangoDB контейнер
docker exec -it mobile-rag-arangodb bash
```

## 🔍 Мониторинг

### Проверка статуса
```bash
# Статус всех контейнеров
docker-compose ps

# Health check API
curl http://localhost:8000/health | jq

# Статус ArangoDB
curl http://localhost:8529/_api/version
```

## 🚨 Troubleshooting

### Частые проблемы
1. **Порт 8000 занят**: Остановите другие сервисы или измените порт в docker-compose.yml
2. **Порт 8529 занят**: Остановите другие экземпляры ArangoDB
3. **GEMINI_API_KEY не указан**: Проверьте файл .env
4. **ArangoDB не запускается**: Проверьте права на папки томов

### Полная перезагрузка
```bash
make clean  # Удаляет все контейнеры и тома
make setup  # Пересоздает .env
make up     # Запускает заново
```

---

**Последнее обновление**: 2025-09-16
**Версия проекта**: MVP v0.0.1