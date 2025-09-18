/**
 * WebSocket клиент для живого RAG чата
 */
class LiveRAGClient {
    constructor(userId = 'demo_user') {
        this.userId = userId;
        this.ws = null;
        this.isConnected = false;
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 1000;
        
        this.init();
    }
    
    init() {
        this.connect();
        this.setupEventHandlers();
    }
    
    connect() {
        const wsUrl = `ws://localhost:8003/ws/${this.userId}`;
        this.ws = new WebSocket(wsUrl);
        
        this.ws.onopen = () => {
            console.log('🔗 WebSocket подключен');
            this.isConnected = true;
            this.reconnectAttempts = 0;
            this.updateConnectionStatus('connected');
        };
        
        this.ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            this.handleMessage(data);
        };
        
        this.ws.onclose = () => {
            console.log('❌ WebSocket отключен');
            this.isConnected = false;
            this.updateConnectionStatus('disconnected');
            this.attemptReconnect();
        };
        
        this.ws.onerror = (error) => {
            console.error('🚨 WebSocket ошибка:', error);
            this.updateConnectionStatus('error');
        };
    }
    
    attemptReconnect() {
        if (this.reconnectAttempts < this.maxReconnectAttempts) {
            this.reconnectAttempts++;
            console.log(`🔄 Попытка переподключения ${this.reconnectAttempts}/${this.maxReconnectAttempts}`);
            
            setTimeout(() => {
                this.connect();
            }, this.reconnectDelay * this.reconnectAttempts);
        }
    }
    
    handleMessage(data) {
        switch (data.type) {
            case 'chat_stream':
                this.handleChatStream(data);
                break;
            case 'typing':
                this.handleTypingIndicator(data);
                break;
            case 'system_status':
                this.handleSystemStatus(data);
                break;
            case 'mcp_progress':
                this.handleMCPProgress(data);
                break;
            case 'mcp_result':
                this.handleMCPResult(data);
                break;
            case 'error':
                this.handleError(data);
                break;
            case 'system_notification':
                this.handleSystemNotification(data);
                break;
        }
    }
    
    handleChatStream(data) {
        const chatArea = document.getElementById('chatArea');
        let streamingMessage = document.getElementById('streaming-message');
        
        if (!streamingMessage) {
            // Создаем новое сообщение для потока
            streamingMessage = document.createElement('div');
            streamingMessage.id = 'streaming-message';
            streamingMessage.className = 'message bot streaming';
            streamingMessage.innerHTML = `
                <div class="message-bubble">
                    <div class="streaming-content"></div>
                    <div class="cursor">|</div>
                </div>
            `;
            chatArea.appendChild(streamingMessage);
        }
        
        const contentEl = streamingMessage.querySelector('.streaming-content');
        contentEl.textContent = data.content;
        
        if (data.is_complete) {
            // Завершаем поток и добавляем метаданные
            streamingMessage.id = '';
            streamingMessage.classList.remove('streaming');
            
            const cursor = streamingMessage.querySelector('.cursor');
            if (cursor) cursor.remove();
            
            // Добавляем источники и токены
            if (data.sources && data.sources.length > 0) {
                const sourcesEl = document.createElement('div');
                sourcesEl.className = 'sources';
                sourcesEl.textContent = `Источники: ${data.sources.join(', ')}`;
                streamingMessage.querySelector('.message-bubble').appendChild(sourcesEl);
            }
            
            if (data.tokens) {
                const tokensEl = document.createElement('div');
                tokensEl.className = 'token-info';
                tokensEl.textContent = `📊 ${data.tokens.input}→${data.tokens.output} токенов`;
                streamingMessage.querySelector('.message-bubble').appendChild(tokensEl);
            }
            
            if (data.cost) {
                const costEl = document.createElement('div');
                costEl.className = 'cost-info';
                costEl.textContent = `💰 $${data.cost.total_cost.toFixed(6)}`;
                streamingMessage.querySelector('.message-bubble').appendChild(costEl);
            }
        }
        
        chatArea.scrollTop = chatArea.scrollHeight;
    }
    
    handleTypingIndicator(data) {
        let typingIndicator = document.getElementById('typing-indicator');
        
        if (data.status && !typingIndicator) {
            // Показываем индикатор печатания
            typingIndicator = document.createElement('div');
            typingIndicator.id = 'typing-indicator';
            typingIndicator.className = 'message bot typing';
            typingIndicator.innerHTML = `
                <div class="message-bubble">
                    <div class="typing-dots">
                        <span></span><span></span><span></span>
                    </div>
                </div>
            `;
            document.getElementById('chatArea').appendChild(typingIndicator);
        } else if (!data.status && typingIndicator) {
            // Убираем индикатор
            typingIndicator.remove();
        }
    }
    
    handleSystemStatus(data) {
        // Обновляем статусы в реальном времени
        this.updateServiceStatus('apiStatus', data.api);
        this.updateServiceStatus('dbStatus', data.database);
        this.updateServiceStatus('geminiStatus', data.ai);
        this.updateServiceStatus('mcpStatus', data.mcp);
    }
    
    handleMCPProgress(data) {
        console.log('🔧 MCP прогресс:', data);
        // Здесь можно показать прогресс-бар
    }
    
    handleMCPResult(data) {
        console.log('✅ MCP результат:', data);
        this.showNotification(data.result, 'success');
    }
    
    handleError(data) {
        console.error('❌ Ошибка:', data.message);
        this.showNotification(data.message, 'error');
    }
    
    handleSystemNotification(data) {
        this.showNotification(data.message, data.level || 'info');
    }
    
    // Методы отправки сообщений
    sendChatMessage(message) {
        if (this.isConnected) {
            this.ws.send(JSON.stringify({
                type: 'chat',
                message: message
            }));
        }
    }
    
    requestStatusUpdate() {
        if (this.isConnected) {
            this.ws.send(JSON.stringify({
                type: 'status_check'
            }));
        }
    }
    
    sendMCPCommand(command) {
        if (this.isConnected) {
            this.ws.send(JSON.stringify({
                type: 'mcp_command',
                command: command
            }));
        }
    }
    
    // Вспомогательные методы
    updateConnectionStatus(status) {
        const statusEl = document.getElementById('connection-status');
        if (statusEl) {
            statusEl.className = `connection-status ${status}`;
            statusEl.textContent = {
                'connected': '🟢 Подключено',
                'disconnected': '🔴 Отключено', 
                'error': '🟡 Ошибка'
            }[status];
        }
    }
    
    updateServiceStatus(elementId, status) {
        const element = document.getElementById(elementId);
        if (element) {
            element.className = `status-item ${status}`;
            const textEl = element.querySelector('p');
            if (textEl) {
                textEl.textContent = {
                    'healthy': '✅ Работает',
                    'warning': '⚠️ Предупреждение',
                    'error': '❌ Ошибка'
                }[status] || status;
            }
        }
    }
    
    showNotification(message, type = 'info') {
        // Простые уведомления
        const notification = document.createElement('div');
        notification.className = `notification ${type}`;
        notification.textContent = message;
        
        document.body.appendChild(notification);
        
        setTimeout(() => {
            notification.remove();
        }, 5000);
    }
    
    setupEventHandlers() {
        // Автоматическая проверка статуса каждые 30 секунд
        setInterval(() => {
            if (this.isConnected) {
                this.requestStatusUpdate();
            }
        }, 30000);
    }
}

// Глобальный экземпляр
let liveRAG = null;

// Инициализация при загрузке страницы
document.addEventListener('DOMContentLoaded', () => {
    liveRAG = new LiveRAGClient();
    
    // Интеграция с существующим мессенджером
    if (window.RAGMessenger) {
        const originalSendMessage = window.RAGMessenger.prototype.sendMessage;
        window.RAGMessenger.prototype.sendMessage = function() {
            const input = document.getElementById('messageInput');
            const message = input.value.trim();
            
            if (message && liveRAG && liveRAG.isConnected) {
                // Используем WebSocket для живого чата
                this.addMessage(message, 'user');
                input.value = '';
                liveRAG.sendChatMessage(message);
            } else {
                // Fallback на обычный HTTP
                originalSendMessage.call(this);
            }
        };
    }
});