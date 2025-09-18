#!/bin/bash
# Mobile RAG Server - Скрипт запуска

echo "🚀 Запуск Mobile RAG Server v0.1.0"
echo "=================================="

# Проверка зависимостей
echo "📦 Проверка зависимостей..."
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 не найден"
    exit 1
fi

# Запуск RAG сервера
echo "🔧 Запуск RAG API сервера..."
nohup python3 app.py > server.log 2>&1 &
RAG_PID=$!
echo "✅ RAG сервер запущен (PID: $RAG_PID)"

# Ожидание запуска
echo "⏳ Ожидание инициализации сервера..."
sleep 5

# Проверка статуса
echo "🔍 Проверка статуса сервера..."
if curl -s http://localhost:8003/health > /dev/null; then
    echo "✅ Сервер успешно запущен!"
else
    echo "❌ Ошибка запуска сервера"
    exit 1
fi

echo ""
echo "🌐 Доступные интерфейсы:"
echo "📊 Панель управления: http://localhost:8003 или index.html"
echo "🔧 API Health: http://localhost:8003/health"
echo "📚 Swagger UI: http://localhost:8003/docs"
echo "💬 Мессенджер v2: messenger_v2.html"
echo "💬 Мессенджер v3: messenger_v3.html"
echo "📱 Ionic App: ionic-messenger.html"
echo ""
echo "🛑 Для остановки: ./stop.sh или pkill -f 'python3 app.py'"
echo "📋 Логи сервера: tail -f server.log"