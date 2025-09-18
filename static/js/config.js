// Конфигурация приложения
const CONFIG = {
    API_BASE: 'http://localhost:8003',
    
    MODELS: {
        'gemini-2.5-flash': {
            name: 'Gemini 2.5 Flash',
            pricing: '$0.30/$2.50'
        },
        'gemini-2.0-flash': {
            name: 'Gemini 2.0 Flash', 
            pricing: '$0.10/$0.40'
        },
        'gemini-2.0-flash-lite': {
            name: 'Gemini 2.0 Flash Lite',
            pricing: '$0.075/$0.30'
        }
    },
    
    QUICK_ACTIONS: [
        {
            icon: '📄',
            label: 'Добавить',
            message: 'Добавь документ в коллекцию идеи'
        },
        {
            icon: '📋',
            label: 'Коллекции',
            message: 'Покажи все коллекции'
        },
        {
            icon: '✏️',
            label: 'Редактировать',
            message: 'Обнови документ 123'
        },
        {
            icon: '🧠',
            label: 'Поиск AI',
            message: 'Найди похожие документы о искусственном интеллекте'
        }
    ],
    
    STATUS_MESSAGES: {
        connecting: 'Подключение к серверу...',
        healthy: '🟢 Сервер подключен',
        warning: '🟡 Сервер работает с ограничениями',
        error: '🔴 Сервер недоступен'
    },
    
    DEFAULT_USER_ID: 'messenger_user'
};