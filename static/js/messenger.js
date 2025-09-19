// RAG Мессенджер v2 - JavaScript
class RAGMessenger {
    constructor() {
        this.API_BASE = CONFIG.API_BASE;
        this.isLoading = false;
        this.csrfToken = null;
        this.init();
    }

    init() {
        this.bindEvents();
        this.checkServerStatus();
        this.initCSRF();
    }

    bindEvents() {
        document.getElementById('messageInput').addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !this.isLoading) {
                this.sendMessage();
            }
        });

        document.getElementById('sendBtn').addEventListener('click', () => {
            this.sendMessage();
        });

        // Быстрые кнопки
        document.querySelectorAll('.quick-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const message = e.target.getAttribute('data-message');
                if (message) {
                    this.sendQuickMessage(message);
                }
            });
        });
    }

    async checkServerStatus() {
        try {
            const response = await fetch(`${this.API_BASE}/health`);
            const data = await response.json();
            
            const statusEl = document.getElementById('status');
            if (data.status === 'healthy') {
                statusEl.textContent = '🟢 Сервер подключен';
                statusEl.className = 'status healthy';
            } else {
                statusEl.textContent = '🟡 Сервер работает с ограничениями';
                statusEl.className = 'status warning';
            }
        } catch (error) {
            const statusEl = document.getElementById('status');
            statusEl.textContent = '🔴 Сервер недоступен';
            statusEl.className = 'status error';
        }
    }

    sendQuickMessage(message) {
        if (this.isLoading) return;
        
        const input = document.getElementById('messageInput');
        input.value = message;
        input.focus();
        this.sendMessage();
    }

    async sendMessage() {
        const input = document.getElementById('messageInput');
        const message = input.value.trim();
        const selectedModel = document.getElementById('modelSelect').value;
        
        if (!message || this.isLoading) return;

        this.addMessage(message, 'user');
        input.value = '';
        
        this.showLoading();
        
        try {
            const headers = {
                'Content-Type': 'application/json',
            };
            
            // Добавляем CSRF токен если доступен
            if (this.csrfToken) {
                headers['X-CSRF-Token'] = this.csrfToken;
            }
            
            const response = await fetch(`${this.API_BASE}/chat`, {
                method: 'POST',
                headers: headers,
                body: JSON.stringify({
                    message: this.sanitizeInput(message),
                    user_id: CONFIG.DEFAULT_USER_ID,
                    model: selectedModel
                })
            });

            const data = await response.json();
            
            this.hideLoading();
            
            if (response.ok) {
                this.addMessage(data.response, 'bot', data.sources, data.tokens, data.cost);
            } else {
                this.addMessage(`Ошибка: ${data.detail || 'Неизвестная ошибка'}`, 'bot');
            }
        } catch (error) {
            this.hideLoading();
            this.addMessage('Ошибка подключения к серверу', 'bot');
        }
    }

    addMessage(text, sender, sources = [], tokens = null, cost = null) {
        const chatArea = document.getElementById('chatArea');
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${sender}`;

        // Ensure text is a string
        if (typeof text !== 'string') {
            if (text && typeof text === 'object' && text.response) {
                text = text.response;
            } else if (text && typeof text === 'object') {
                text = JSON.stringify(text, null, 2);
            } else {
                text = String(text);
            }
        }

        let sourcesHtml = '';
        if (sources && sources.length > 0) {
            const sourcesList = sources.map(source =>
                typeof source === 'string' ? source : (source.title || source.id || source.url || '[Источник]')
            ).join(', ');
            sourcesHtml = `<div class="sources">Источники: ${sourcesList}</div>`;
        }
        
        let tokenHtml = '';
        if (tokens && sender === 'bot') {
            tokenHtml = `<div class="token-info">📊 ${tokens.input}→${tokens.output} токенов (${tokens.model})</div>`;
        }
        
        let costHtml = '';
        if (cost && sender === 'bot') {
            let breakdown = '';
            if (cost.input_cost !== undefined && cost.output_cost !== undefined) {
                breakdown = `<div class="cost-breakdown">📥 Вход: $${cost.input_cost.toFixed(6)} | 📤 Выход: $${cost.output_cost.toFixed(6)}</div>`;
            }
            costHtml = `<div class="cost-info">💰 $${cost.total_cost.toFixed(6)} (${cost.model_name})${breakdown}</div>`;
        }
        
        messageDiv.innerHTML = `
            <div class="message-bubble">
                ${text}
                ${sourcesHtml}
                ${tokenHtml}
                ${costHtml}
            </div>
        `;
        
        chatArea.appendChild(messageDiv);
        chatArea.scrollTop = chatArea.scrollHeight;
    }

    showLoading() {
        this.isLoading = true;
        const sendBtn = document.getElementById('sendBtn');
        sendBtn.disabled = true;
        
        const chatArea = document.getElementById('chatArea');
        const loadingDiv = document.createElement('div');
        loadingDiv.className = 'message bot';
        loadingDiv.id = 'loadingMessage';
        loadingDiv.innerHTML = `
            <div class="message-bubble">
                <div class="loading">
                    Думаю...
                    <div class="loading-dots">
                        <div class="loading-dot"></div>
                        <div class="loading-dot"></div>
                        <div class="loading-dot"></div>
                    </div>
                </div>
            </div>
        `;
        
        chatArea.appendChild(loadingDiv);
        chatArea.scrollTop = chatArea.scrollHeight;
    }

    hideLoading() {
        this.isLoading = false;
        const sendBtn = document.getElementById('sendBtn');
        sendBtn.disabled = false;
        
        const loadingMessage = document.getElementById('loadingMessage');
        if (loadingMessage) {
            loadingMessage.remove();
        }
    }
    
    async initCSRF() {
        try {
            const response = await fetch(`${this.API_BASE}/csrf-token`);
            if (response.ok) {
                const data = await response.json();
                this.csrfToken = data.token;
            }
        } catch (error) {
            console.warn('Не удалось получить CSRF токен:', error);
        }
    }
    
    sanitizeInput(input) {
        // Простая санитизация HTML
        const div = document.createElement('div');
        div.textContent = input;
        return div.innerHTML;
    }
}

// Инициализация при загрузке страницы
document.addEventListener('DOMContentLoaded', () => {
    new RAGMessenger();
});
