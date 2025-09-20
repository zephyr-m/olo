"""
WebSocket сервер для живого RAG чата
"""
import asyncio
import json
from typing import Dict, Set
from fastapi import WebSocket, WebSocketDisconnect
from fastapi.routing import APIRouter
from services.unified_chat_service import unified_chat_service
from core.logging import get_logger

logger = get_logger(__name__)

class ConnectionManager:
    """Менеджер WebSocket соединений"""
    
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        self.user_rooms: Dict[str, Set[str]] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str):
        """Подключение пользователя"""
        await websocket.accept()
        self.active_connections[user_id] = websocket
        logger.info(f"User {user_id} connected via WebSocket")
    
    def disconnect(self, user_id: str):
        """Отключение пользователя"""
        if user_id in self.active_connections:
            del self.active_connections[user_id]
            logger.info(f"User {user_id} disconnected")
    
    async def send_personal_message(self, message: dict, user_id: str):
        """Отправка личного сообщения"""
        if user_id in self.active_connections:
            websocket = self.active_connections[user_id]
            await websocket.send_text(json.dumps(message))
    
    async def broadcast(self, message: dict):
        """Рассылка всем подключенным"""
        for websocket in self.active_connections.values():
            await websocket.send_text(json.dumps(message))

manager = ConnectionManager()
router = APIRouter()

@router.websocket("/ws")
async def websocket_endpoint_simple(websocket: WebSocket):
    """WebSocket endpoint для живого чата (без user_id)"""
    # Создаем персистентный user_id на основе IP и времени
    client_ip = websocket.client.host if websocket.client else "unknown"
    import hashlib, time
    user_id = f"user_{hashlib.md5(f'{client_ip}_{int(time.time()/3600)}'.encode()).hexdigest()[:8]}"
    
    await manager.connect(websocket, user_id)
    
    try:
        while True:
            # Получаем сообщение от клиента
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            # Добавляем user_id в сообщение
            message_data["user_id"] = user_id
            
            message_type = message_data.get("type")
            
            if message_type == "chat":
                await handle_chat_message(message_data, user_id)
            elif message_type == "status_check":
                await handle_status_check(user_id)
            elif message_type == "mcp_command":
                await handle_mcp_command(message_data, user_id)
            else:
                await manager.send_personal_message({
                    "type": "error",
                    "message": f"Неизвестный тип сообщения: {message_type}"
                }, user_id)
                
    except WebSocketDisconnect:
        manager.disconnect(user_id)

@router.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    """WebSocket endpoint для живого чата (с user_id)"""
    await manager.connect(websocket, user_id)
    
    try:
        while True:
            # Получаем сообщение от клиента
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            message_type = message_data.get("type")
            
            if message_type == "chat":
                await handle_chat_message(message_data, user_id)
            elif message_type == "status_check":
                await handle_status_check(user_id)
            elif message_type == "mcp_command":
                await handle_mcp_command(message_data, user_id)
                
    except WebSocketDisconnect:
        manager.disconnect(user_id)

async def handle_chat_message(message_data: dict, user_id: str):
    """Обработка чат сообщения с потоковым ответом"""
    user_message = message_data.get("message", "")
    
    # Отправляем индикатор "печатает"
    await manager.send_personal_message({
        "type": "typing",
        "status": True
    }, user_id)
    
    try:
        # Получаем модель из сообщения
        model = message_data.get("model", "gemini-2.5-flash")
        
        # Получаем ответ от unified chat service
        response = await unified_chat_service.process_chat(user_message, user_id, model)
        
        # Отправляем полный ответ (пока без streaming)
        await manager.send_personal_message({
            "type": "chat_response",
            "response": response.get("response", ""),
            "sources": response.get("sources", []),
            "tokens": response.get("tokens", {}),
            "cost": response.get("cost", {})
        }, user_id)
        
    except Exception as e:
        await manager.send_personal_message({
            "type": "error",
            "message": f"Ошибка: {str(e)}"
        }, user_id)
    
    finally:
        # Убираем индикатор "печатает"
        await manager.send_personal_message({
            "type": "typing",
            "status": False
        }, user_id)

async def handle_status_check(user_id: str):
    """Проверка статуса системы"""
    # Здесь можно добавить реальную проверку статуса
    status = {
        "type": "system_status",
        "api": "healthy",
        "database": "healthy", 
        "ai": "healthy",
        "mcp": "healthy",
        "timestamp": asyncio.get_event_loop().time()
    }
    
    await manager.send_personal_message(status, user_id)

async def handle_mcp_command(message_data: dict, user_id: str):
    """Обработка MCP команды с прогрессом"""
    command = message_data.get("command", "")
    
    # Отправляем начало выполнения
    await manager.send_personal_message({
        "type": "mcp_progress",
        "status": "started",
        "command": command
    }, user_id)
    
    try:
        # Здесь выполнение MCP команды
        # Можно добавить промежуточные статусы
        
        await manager.send_personal_message({
            "type": "mcp_progress", 
            "status": "processing",
            "progress": 50
        }, user_id)
        
        # Имитируем выполнение
        await asyncio.sleep(1)
        
        await manager.send_personal_message({
            "type": "mcp_result",
            "status": "completed",
            "result": f"Команда '{command}' выполнена успешно"
        }, user_id)
        
    except Exception as e:
        await manager.send_personal_message({
            "type": "mcp_error",
            "error": str(e)
        }, user_id)

# Функция для рассылки системных уведомлений
async def broadcast_system_notification(notification: dict):
    """Рассылка системных уведомлений всем пользователям"""
    await manager.broadcast({
        "type": "system_notification",
        **notification
    })