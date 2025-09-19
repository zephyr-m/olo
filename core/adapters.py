"""
Адаптеры для интеграции существующих сервисов с новой архитектурой
"""
import logging
from typing import Dict, Any, List, Optional
from core.interfaces import IChatService, IMCPService, IDocumentService, IEmbeddingService, IHealthService
from services.unified_chat_service import unified_chat_service
from services.unified_mcp_service import unified_mcp_service
from services.embedding_service import embedding_service
from database.connection import db_manager
from utils.datetime_utils import get_utc_now, format_datetime
from utils.validators import validate_text_input, validate_page_params
from config.settings import settings

logger = logging.getLogger(__name__)


class ChatServiceAdapter(IChatService):
    """Адаптер для чат сервиса"""
    
    async def process_chat(self, message: str, user_id: str, model: str) -> Dict[str, Any]:
        return await unified_chat_service.process_chat(message, user_id, model)


class MCPServiceAdapter(IMCPService):
    """Адаптер для MCP сервиса"""
    
    async def execute_tool(self, tool_name: str, **params) -> Dict[str, Any]:
        return await unified_mcp_service.execute_tool(tool_name, **params)
    
    def parse_mcp_command(self, response: str) -> Optional[Dict[str, Any]]:
        return unified_mcp_service.parse_mcp_command(response)


class DocumentServiceAdapter(IDocumentService):
    """Адаптер для сервиса документов"""
    
    async def create_document(self, title: str, content: str, metadata: Dict = None) -> Dict[str, Any]:
        try:
            # Валидация
            title = validate_text_input(title, max_length=200)
            content = validate_text_input(content, max_length=50000)
            
            # При отключенной ArangoDB используем только ChromaDB
            if settings.disable_arangodb:
                logger.info("Creating document in ChromaDB only (ArangoDB disabled)")
                from services.embedding_service import embedding_service
                
                doc_data = {
                    "content": content,
                    "metadata": {
                        "title": title,
                        **(metadata or {}),
                        "created_at": format_datetime(get_utc_now())
                    }
                }
                
                # Добавляем в ChromaDB
                embedding_service.add_document_to_store(doc_data)
                
                return {
                    "success": True,
                    "document_id": "chromadb_" + str(hash(content + title))[-8:],
                    "document_key": "chromadb_document"
                }
            
            db = db_manager.get_database()
            if not db:
                return {"success": False, "error": "Database not available"}
            
            now = format_datetime(get_utc_now())
            document_data = {
                "title": title,
                "content": content,
                "metadata": metadata or {},
                "created_at": now,
                "updated_at": now
            }
            
            collection = db.collection('documents')
            result = collection.insert(document_data)
            
            return {
                "success": True,
                "document_id": result['_key'],
                "document_key": result['_id']
            }
            
        except Exception as e:
            logger.error(f"Document creation failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_documents(self, page: int, size: int, collection: str = None) -> Dict[str, Any]:
        try:
            # Валидация
            page, size = validate_page_params(page, size, settings.max_page_size)
            
            # При отключенной ArangoDB возвращаем пустой список
            if settings.disable_arangodb:
                logger.info("Getting documents from ChromaDB (ArangoDB disabled)")
                return {
                    "documents": [],
                    "total": 0,
                    "page": page,
                    "size": size,
                    "message": "Documents stored in ChromaDB vector store"
                }
            
            db = db_manager.get_database()
            if not db:
                return {"documents": [], "total": 0, "page": page, "size": size}
            
            # Используем оптимизированный запрос
            from database.queries import OptimizedQueries
            query = OptimizedQueries.get_documents_with_count(page, size, collection)
            
            bind_vars = {}
            if collection:
                bind_vars['collection'] = collection
            
            cursor = db.aql.execute(query, bind_vars=bind_vars)
            result = list(cursor)[0]
            
            return {
                "documents": result['documents'],
                "total": result['total'],
                "page": result['page'],
                "size": result['size'],
                "pages": (result['total'] + size - 1) // size
            }
            
        except Exception as e:
            logger.error(f"Document retrieval failed: {e}")
            return {"documents": [], "total": 0, "page": page, "size": size}


class EmbeddingServiceAdapter(IEmbeddingService):
    """Адаптер для сервиса эмбеддингов"""
    
    def generate_embedding(self, text: str) -> List[float]:
        return embedding_service.generate_embedding(text) or []
    
    def cosine_similarity(self, emb1: List[float], emb2: List[float]) -> float:
        return embedding_service.cosine_similarity(emb1, emb2)


class HealthServiceAdapter(IHealthService):
    """Адаптер для сервиса здоровья"""
    
    async def check_health(self) -> Dict[str, Any]:
        try:
            # Проверка базы данных
            if settings.disable_arangodb:
                db_status = "disabled"
            else:
                db_status = "healthy"
                db = db_manager.get_database()
                if not db:
                    db_status = "offline"
                else:
                    try:
                        db.properties()
                    except:
                        db_status = "error"
            
            # Проверка Gemini
            gemini_status = "healthy"
            try:
                from services.gemini_service import gemini_service
                if not gemini_service.is_available():
                    gemini_status = "offline"
            except:
                gemini_status = "error"
            
            # Проверка MCP
            mcp_status = "healthy"
            try:
                mcp_result = await unified_mcp_service.execute_tool("get_stats")
                if not mcp_result.get("success"):
                    mcp_status = "warning"
            except:
                mcp_status = "error"
            
            overall_status = "healthy"
            # При отключенной ArangoDB статус может быть здоровым
            if settings.disable_arangodb:
                if gemini_status == "offline":
                    overall_status = "degraded"
                elif gemini_status == "error":
                    overall_status = "error"
            else:
                if db_status == "offline" or gemini_status == "offline":
                    overall_status = "degraded"
                elif db_status == "error" or gemini_status == "error":
                    overall_status = "error"
            
            return {
                "status": overall_status,
                "version": "0.1.0",
                "services": {
                    "database": db_status,
                    "gemini": gemini_status,
                    "mcp": mcp_status,
                    "embedding": "healthy",
                    "chromadb": "healthy"
                }
            }
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "status": "error",
                "error": str(e),
                "services": {}
            }