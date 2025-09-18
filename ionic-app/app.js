// RAG Мессенджер Ionic - JavaScript
class IonicRAGMessenger {
    constructor() {
        this.API_BASE = 'http://localhost:8003';
        this.isLoading = false;
        this.init();
    }

    init() {
        document.addEventListener('DOMContentLoaded', () => {
            this.checkServerStatus();
            this.setupToasts();
        });
    }

    async setupToasts() {
        // Настройка toast уведомлений
        this.toastController = document.createElement('ion-toast-controller');
        document.body.appendChild(this.toastController);
    }

    async showToast(message, color = 'primary') {
        const toast = document.createElement('ion-toast');
        toast.message = message;
        toast.duration = 2000;
        toast.color = color;
        toast.position = 'top';
        
        document.body.appendChild(toast);
        await toast.present();
    }

    async checkServerStatus() {
        const statusBtn = document.getElementById('statusBtn');
        
        try {
            const response = await fetch(`${this.API_BASE}/health`);
            const data = await response.json();
            
            if (data.status === 'healthy') {
                statusBtn.color = 'success';
                await this.showToast('🟢 Сервер подключен', 'success');
            } else {
                statusBtn.color = 'warning';
                await this.showToast('🟡 Сервер работает с ограничениями', 'warning');
            }
        } catch (error) {
            statusBtn.color = 'danger';
            await this.showToast('🔴 Сервер недоступен', 'danger');
        }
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
            const response = await fetch(`${this.API_BASE}/chat`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    message: message,
                    user_id: 'ionic_user',
                    model: selectedModel
                })
            });

            const data = await response.json();
            
            this.hideLoading();
            
            if (response.ok) {
                this.addMessage(data.response, 'bot', data.sources, data.tokens, data.cost);
            } else {
                this.addMessage(`Ошибка: ${data.detail || 'Неизвестная ошибка'}`, 'bot');
                await this.showToast('Ошибка отправки сообщения', 'danger');
            }
        } catch (error) {
            this.hideLoading();
            this.addMessage('Ошибка подключения к серверу', 'bot');
            await this.showToast('Ошибка подключения', 'danger');
        }
    }

    addMessage(text, sender, sources = [], tokens = null, cost = null) {
        const chatArea = document.getElementById('chatArea');
        const messageCard = document.createElement('ion-card');
        messageCard.className = `message-card ${sender}-message`;
        
        let metaHtml = '';
        if (sender === 'bot') {
            let sourcesText = sources && sources.length > 0 ? `Источники: ${sources.join(', ')}` : '';
            let tokensText = tokens ? `📊 ${tokens.input}→${tokens.output} токенов` : '';
            let costText = '';
            
            if (cost) {
                let breakdown = '';
                if (cost.input_cost !== undefined && cost.output_cost !== undefined) {
                    breakdown = ` (📥 $${cost.input_cost.toFixed(6)} | 📤 $${cost.output_cost.toFixed(6)})`;
                }
                costText = `💰 $${cost.total_cost.toFixed(6)}${breakdown}`;
            }
            
            if (sourcesText || tokensText || costText) {
                metaHtml = `<div class="message-meta ${cost ? 'cost-info' : ''}">${[sourcesText, tokensText, costText].filter(Boolean).join(' • ')}</div>`;
            }
        }
        
        messageCard.innerHTML = `
            <ion-card-content>
                ${text}
                ${metaHtml}
            </ion-card-content>
        `;
        
        chatArea.appendChild(messageCard);
        
        // Прокрутка к последнему сообщению
        setTimeout(() => {
            messageCard.scrollIntoView({ behavior: 'smooth', block: 'end' });
        }, 100);
    }

    showLoading() {
        this.isLoading = true;
        const sendBtn = document.getElementById('sendBtn');
        sendBtn.disabled = true;
        
        const chatArea = document.getElementById('chatArea');
        const loadingCard = document.createElement('ion-card');
        loadingCard.className = 'message-card bot-message';
        loadingCard.id = 'loadingMessage';
        loadingCard.innerHTML = `
            <ion-card-content>
                <div class="loading-message">
                    <ion-spinner name="dots"></ion-spinner>
                    Думаю...
                </div>
            </ion-card-content>
        `;
        
        chatArea.appendChild(loadingCard);
        
        setTimeout(() => {
            loadingCard.scrollIntoView({ behavior: 'smooth', block: 'end' });
        }, 100);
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
}

// Глобальные функции для HTML
const messenger = new IonicRAGMessenger();

function sendMessage() {
    messenger.sendMessage();
}

function sendQuickMessage(message) {
    if (messenger.isLoading) return;
    
    document.getElementById('messageInput').value = message;
    messenger.sendMessage();
}

function handleKeyPress(event) {
    if (event.key === 'Enter' && !messenger.isLoading) {
        messenger.sendMessage();
    }
}