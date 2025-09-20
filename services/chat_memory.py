"""
Сервис памяти чата для сохранения контекста пользователей
"""
import json
import os
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)

class ChatMemory:
    """Сервис для сохранения памяти чатов в файлах"""
    
    def __init__(self, storage_dir: str = "./chat_memory"):
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(exist_ok=True)
        
        # Максимальное количество сообщений в памяти
        self.max_history = 50
        
    def _get_user_file(self, user_id: str) -> Path:
        """Получить путь к файлу пользователя"""
        safe_user_id = "".join(c for c in user_id if c.isalnum() or c in "_-.")
        return self.storage_dir / f"{safe_user_id}.json"
    
    def save_message(self, user_id: str, message: str, response: str, metadata: Dict = None) -> bool:
        """Сохранить сообщение в память"""
        try:
            user_file = self._get_user_file(user_id)
            
            # Загружаем существующую историю
            history = self.get_chat_history(user_id)
            
            # Добавляем новое сообщение
            new_entry = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "message": message,
                "response": response,
                "metadata": metadata or {}
            }
            
            history.append(new_entry)
            
            # Ограничиваем размер истории
            if len(history) > self.max_history:
                history = history[-self.max_history:]
            
            # Сохраняем в файл
            with open(user_file, 'w', encoding='utf-8') as f:
                json.dump({
                    "user_id": user_id,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "last_updated": datetime.now(timezone.utc).isoformat(),
                    "history": history
                }, f, ensure_ascii=False, indent=2)
            
            logger.info(f"💾 Сохранено сообщение для пользователя {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка сохранения сообщения: {e}")
            return False
    
    def get_chat_history(self, user_id: str, limit: int = 15) -> List[Dict[str, Any]]:
        """Получить историю чата пользователя"""
        try:
            user_file = self._get_user_file(user_id)
            
            if not user_file.exists():
                return []
            
            with open(user_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            history = data.get("history", [])
            
            # Возвращаем последние N сообщений
            return history[-limit:] if limit else history
            
        except Exception as e:
            logger.error(f"Ошибка загрузки истории для {user_id}: {e}")
            return []
    
    def get_user_context(self, user_id: str) -> Dict[str, Any]:
        """Получить контекст пользователя (имя, предпочтения и т.д.)"""
        try:
            user_file = self._get_user_file(user_id)
            
            if not user_file.exists():
                return {}
            
            with open(user_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Сначала проверяем сохраненный контекст
            saved_context = data.get("context", {})
            if saved_context:
                return saved_context
            
            # Если нет сохраненного контекста, извлекаем из истории
            context = {}
            
            for entry in data.get("history", []):
                message = entry.get("message", "").lower()
                
                # Улучшенное извлечение имени с различными паттернами
                name = self._extract_name_from_message(message)
                if name:
                    context["name"] = name
                    # Автоматически сохраняем найденный контекст
                    self.save_user_context(user_id, context)
                    break
            
            return context
            
        except Exception as e:
            logger.error(f"Ошибка получения контекста для {user_id}: {e}")
            return {}
    
    def _extract_name_from_message(self, message: str) -> Optional[str]:
        """Извлечь имя из сообщения используя различные паттерны"""
        import re
        
        # Паттерны для извлечения имени
        patterns = [
            r"меня зовут\s+(\w+)",
            r"мое имя\s+(\w+)",
            r"я\s+(\w+)",
            r"зовите меня\s+(\w+)",
            r"можете называть меня\s+(\w+)",
            r"представлюсь[:\s]*(\w+)",
            r"я\s*[-–]\s*(\w+)",
            r"имя[:\s]*(\w+)"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, message, re.IGNORECASE)
            if match:
                name = match.group(1).strip()
                # Проверяем, что это похоже на имя (не служебное слово)
                if len(name) > 1 and name.lower() not in ['это', 'тут', 'есть', 'был', 'была', 'буду', 'будет']:
                    return name.capitalize()
        
        return None
    
    def save_user_context(self, user_id: str, context: Dict[str, Any]) -> bool:
        """Сохранить контекст пользователя"""
        try:
            user_file = self._get_user_file(user_id)
            
            # Загружаем существующие данные
            if user_file.exists():
                with open(user_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
            else:
                data = {
                    "user_id": user_id,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "history": []
                }
            
            # Обновляем контекст
            data["context"] = context
            data["last_updated"] = datetime.now(timezone.utc).isoformat()
            
            # Сохраняем
            with open(user_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"💾 Контекст сохранен для пользователя {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Ошибка сохранения контекста: {e}")
            return False
    
    def clear_history(self, user_id: str) -> bool:
        """Очистить историю пользователя"""
        try:
            user_file = self._get_user_file(user_id)
            
            if user_file.exists():
                user_file.unlink()
                logger.info(f"🗑️ История пользователя {user_id} очищена")
            
            return True
            
        except Exception as e:
            logger.error(f"Ошибка очистки истории: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        """Получить статистику памяти"""
        try:
            files = list(self.storage_dir.glob("*.json"))
            total_users = len(files)
            total_size = sum(f.stat().st_size for f in files)
            
            return {
                "total_users": total_users,
                "storage_path": str(self.storage_dir),
                "total_size_bytes": total_size,
                "total_size_mb": round(total_size / 1024 / 1024, 2)
            }
            
        except Exception as e:
            logger.error(f"Ошибка получения статистики: {e}")
            return {"error": str(e)}


# Глобальный экземпляр
chat_memory = ChatMemory()