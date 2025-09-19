"""Роутеры для документов (оптимизированные)"""
from fastapi import APIRouter, HTTPException, Depends, Query
from arango.exceptions import ArangoError
from models.schemas import DocumentRequest, DocumentResponse
from database.connection import db_manager
from database.queries import OptimizedQueries
from utils.datetime_utils import get_utc_now, format_datetime
from utils.validators import validate_page_params, sanitize_log_input
from utils.cache import cache, cached, cache_key_for_documents
from utils.exceptions import DatabaseException, ValidationException
from utils.error_handler import ErrorHandler
from config.settings import settings
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/documents", tags=["documents"])

# Import embedding service for ChromaDB storage
from services.embedding_service import embedding_service


# def get_database():
#     """Dependency для проверки БД"""
#     if not db_manager.get_database():
#         raise HTTPException(status_code=503, detail="ArangoDB недоступна")
#     return db_manager.get_database()


@router.post("/", response_model=DocumentResponse)
async def add_document(request: DocumentRequest): # Удалена зависимость от get_database
    """Добавление документов в базу знаний"""
    try:
        now = format_datetime(get_utc_now())
        document_data = {
            "title": request.title,
            "content": request.content,
            "metadata": request.metadata,
            "created_at": now,
            "updated_at": now
        }
        
        # collection = db.collection('documents') # Закомментировано
        # result = collection.insert(document_data) # Закомментировано

        # logger.info(f"Документ сохранён: {sanitize_log_input(request.title)} с ID: {result['_key']}") # Закомментировано

        # Also add to ChromaDB vector store for context storage
        chroma_doc = {
            "content": request.content,
            "metadata": {
                "title": request.title,
                **request.metadata,
                # "arangodb_id": result['_key'], # Закомментировано
                "created_at": now
            }
        }
        embedding_service.add_document_to_store(chroma_doc)

        return DocumentResponse(
            status="success",
            message=f"Документ '{request.title}' добавлен в базу знаний (только ChromaDB)",
            document_id="chroma_only", # Заглушка
            document_key="chroma_only" # Заглушка
        )
        
    except Exception as e:
        logger.error(f"Ошибка при добавлении документа: {sanitize_log_input(str(e))}")
        raise HTTPException(status_code=500, detail="Ошибка при добавлении документа")


@router.get("/")
async def get_documents(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    collection: str = Query(None)
): # Удалена зависимость от get_database
    """Оптимизированное получение документов с кэшированием (временно отключено)"""
    logger.warning("ArangoDB document retrieval is temporarily disabled.")
    return {
        "documents": [],
        "total": 0,
        "page": page,
        "size": size,
        "pages": 0
    }
