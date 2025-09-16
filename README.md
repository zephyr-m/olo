# Mobile RAG Server MVP v0.0.1

Серверная часть для мобильного приложения с RAG системой на базе Gemini AI и ArangoDB.

## Стек технологий
- **AI**: Google Gemini API
- **База данных**: ArangoDB с MCP поддержкой
- **Сервер**: Python / FastAPI
- **RAG**: Векторный поиск + Gemini
- **MCP**: Model Context Protocol для автоматического администрирования БД

## Быстрый запуск
```bash
# Создание виртуального окружения
python -m venv venv
source venv/bin/activate

# Установка зависимостей
pip install -r requirements.txt

# Настройка переменных окружения
cp .env.example .env
# Добавьте ваши API ключи и настройки ArangoDB

# Запуск сервера
python app.py
```

## API Endpoints (MVP)
- `GET /health` - проверка работы сервера
- `POST /chat` - отправка запроса в RAG систему
- `POST /documents` - добавление документов в базу знаний

## Версия
0.0.1 - MVP (минимальный функционал для тестирования)