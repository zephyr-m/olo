#!/bin/bash
# Mobile RAG Server - Скрипт остановки

echo "🛑 Остановка Mobile RAG Server v0.1.0"
echo "====================================="

# Остановка RAG сервера
echo "🔧 Остановка RAG API сервера..."
pkill -f "python3 app.py"
if [ $? -eq 0 ]; then
    echo "✅ RAG сервер остановлен"
else
    echo "⚠️ RAG сервер не был запущен"
fi

# Остановка статического сервера (если запущен)
echo "🌐 Остановка статического сервера..."
pkill -f "http.server"
if [ $? -eq 0 ]; then
    echo "✅ Статический сервер остановлен"
else
    echo "⚠️ Статический сервер не был запущен"
fi

echo ""
echo "✅ Все сервисы остановлены"
echo "🚀 Для запуска: ./start.sh"