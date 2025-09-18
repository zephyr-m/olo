# Mobile RAG Server v0.1.0 🚀

Полнофункциональная серверная часть для мобильного приложения с RAG системой на базе **реальной интеграции** с ArangoDB.

## ✨ Что реализовано

### 🎯 Полноценный RAG
- ✅ **Реальная интеграция с ArangoDB** (не заглушки!)
- ✅ **Векторные эмбеддинги** - семантический поиск (768-мерные)
- ✅ **Автосохранение диалогов** в векторную БД
- ✅ **История чатов** и статистика запросов
- ✅ **Контекстные ответы** с указанием источников

### 🐳 Docker Infrastructure
- ✅ **Полная контейнеризация** с Docker Compose
- ✅ **ArangoDB 3.11.0** с готовой RAG схемой
- ✅ **Автоматическая инициализация** коллекций и индексов
- ✅ **Production-ready** конфигурация

### 🔧 MCP Tools (Model Context Protocol)
- ✅ `create_collection(имя)` - создание коллекций
- ✅ `add_document(коллекция, заголовок, текст)` - добавление с эмбеддингом
- ✅ `update_document(id, заголовок, текст)` - редактирование
- ✅ `delete_document(id)` - удаление
- ✅ `list_collections()` - просмотр коллекций
- ✅ `get_stats()` - статистика БД

### 📊 API Endpoints
- `GET /health` - статус всех сервисов
- `POST /chat` - RAG чат с автосохранением
- `POST /documents` - создание документов
- `GET /documents` - список документов с пагинацией
- `POST /embeddings/generate` - генерация эмбеддингов
- `POST /embeddings/similarity` - сравнение текстов

### 💬 Клиентские интерфейсы
- **Панель управления** - `index.html` (главная страница)
- **Мессенджер v2** - `messenger_v2.html` (оригинальный)
- **Мессенджер v3** - `messenger_v3.html` (рефакторированный)
- **Ionic App** - `ionic-messenger.html` + `ionic-app/` (мобильный)

### 🧪 Тестирование
- **Unit тесты** - сервисы, утилиты, БД
- **API тесты** - все endpoints
- **Интеграционные тесты** - полный workflow
- **Покрытие кода** - HTML отчеты

## 🚀 Быстрый запуск

### Автоматический запуск:
```bash
./start.sh
```

### Ручной запуск:
```bash
# Запуск RAG сервера
python3 app.py

# Или через Docker
make setup && make up
```

### Остановка:
```bash
./stop.sh
```

## 🌐 Доступные интерфейсы

После запуска откройте:

- **📊 Панель управления:** `index.html` - главная страница со всеми ссылками
- **🔧 API Health:** http://localhost:8003/health
- **📚 Swagger UI:** http://localhost:8003/docs
- **💬 Мессенджер v2:** `messenger_v2.html`
- **💬 Мессенджер v3:** `messenger_v3.html` 
- **📱 Ionic App:** `ionic-messenger.html`

## 🎯 Версии
- **v0.1.0** - Полноценный RAG с векторными эмбеддингами и автосохранением
- **v0.0.1** - Первоначальный MVP (заглушки)

## 📚 Документация
- **[WARP.md](./WARP.md)** - руководство для Warp AI
- **[SERVICES.md](./SERVICES.md)** - адреса, доступы и troubleshooting

## 🧪 Тестирование

```bash
# Все тесты
make test

# Быстрые тесты
make test-fast

# Покрытие кода
make coverage
```

## 🔧 Разработка

```bash
# Установка зависимостей
pip install -r requirements.txt

# Запуск в режиме разработки
python3 app.py

# Тесты
python run_tests.py
```

**Mobile RAG Server v0.1.0 готов к использованию!** 🎉