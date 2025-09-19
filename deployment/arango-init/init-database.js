// Инициализация базы данных для Mobile RAG Server
// Этот скрипт создаёт необходимые коллекции и индексы для RAG системы

const db = require('@arangodb').db;
const users = require('@arangodb/users');

// Создание базы данных mobile_rag
if (!db._databases().includes('mobile_rag')) {
    db._createDatabase('mobile_rag');
    print('База данных mobile_rag создана');
} else {
    print('База данных mobile_rag уже существует');
}

// Переключаемся на базу mobile_rag
db._useDatabase('mobile_rag');

// Создание коллекции для документов
if (!db._collection('documents')) {
    const documentsCollection = db._createDocumentCollection('documents');
    print('Коллекция documents создана');
    
    // Создание индексов для поиска
    documentsCollection.ensureIndex({
        type: "fulltext",
        fields: ["title", "content"],
        minLength: 2
    });
    
    // Индекс для векторного поиска (будет использоваться позже)
    documentsCollection.ensureIndex({
        type: "persistent",
        fields: ["metadata.embedding_id"],
        sparse: true
    });
    
    print('Индексы для documents созданы');
} else {
    print('Коллекция documents уже существует');
}

// Создание коллекции для чатов/сессий
if (!db._collection('chat_sessions')) {
    const chatCollection = db._createDocumentCollection('chat_sessions');
    print('Коллекция chat_sessions создана');
    
    // Индекс по user_id
    chatCollection.ensureIndex({
        type: "persistent",
        fields: ["user_id"]
    });
    
    // Индекс по времени создания
    chatCollection.ensureIndex({
        type: "persistent",
        fields: ["created_at"]
    });
    
    print('Индексы для chat_sessions созданы');
} else {
    print('Коллекция chat_sessions уже существует');
}

// Создание коллекции для векторных эмбеддингов
if (!db._collection('embeddings')) {
    const embeddingsCollection = db._createDocumentCollection('embeddings');
    print('Коллекция embeddings создана');
    
    // Индекс для связи с документами
    embeddingsCollection.ensureIndex({
        type: "persistent",
        fields: ["document_id"]
    });
    
    print('Индексы для embeddings созданы');
} else {
    print('Коллекция embeddings уже существует');
}

// Создание коллекции для MCP логов
if (!db._collection('mcp_logs')) {
    const mcpCollection = db._createDocumentCollection('mcp_logs');
    print('Коллекция mcp_logs создана');
    
    // Индекс по времени
    mcpCollection.ensureIndex({
        type: "persistent",
        fields: ["timestamp"]
    });
    
    print('Индексы для mcp_logs созданы');
} else {
    print('Коллекция mcp_logs уже существует');
}

// Создание пользователя для приложения (опционально)
try {
    users.save('mobile_rag_user', 'mobile_rag_password', true);
    users.grantDatabase('mobile_rag_user', 'mobile_rag', 'rw');
    print('Пользователь mobile_rag_user создан с правами на базу mobile_rag');
} catch (e) {
    if (e.errorNum === 1702) {
        print('Пользователь mobile_rag_user уже существует');
    } else {
        print('Ошибка при создании пользователя:', e.message);
    }
}

// Добавление тестовых данных
const testDoc = {
    title: "Тестовый документ",
    content: "Это тестовый документ для проверки работы RAG системы. Он содержит базовую информацию для тестирования поиска и векторизации.",
    metadata: {
        source: "test",
        created_at: new Date().toISOString(),
        tags: ["test", "rag", "demo"]
    },
    created_at: new Date().toISOString()
};

try {
    const result = db.documents.save(testDoc);
    print('Тестовый документ добавлен с ID:', result._key);
} catch (e) {
    print('Ошибка при добавлении тестового документа:', e.message);
}

print('Инициализация базы данных завершена!');