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


def get_database():
    """Dependency для проверки БД"""
    if not db_manager.get_database():
        raise HTTPException(status_code=503, detail="ArangoDB недоступна")
    return db_manager.get_database()


@router.post("/", response_model=DocumentResponse)
async def add_document(request: DocumentRequest, db=Depends(get_database)):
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
        
        collection = db.collection('documents')
        result = collection.insert(document_data)

        logger.info(f"Документ сохранён: {sanitize_log_input(request.title)} с ID: {result['_key']}")

        # Also add to ChromaDB vector store for context storage
        chroma_doc = {
            "content": request.content,
            "metadata": {
                "title": request.title,
                **request.metadata,
                "arangodb_id": result['_key'],
                "created_at": now
            }
        }
        embedding_service.add_document_to_store(chroma_doc)

        return DocumentResponse(
            status="success",
            message=f"Документ '{request.title}' добавлен в базы знаний (ArangoDB + ChromaDB)",
            document_id=result['_key'],
            document_key=result['_id']
        )
        
    except ArangoError as e:
        logger.error(f"ArangoDB ошибка: {sanitize_log_input(str(e))}")
        raise HTTPException(status_code=500, detail=f"ArangoDB ошибка: {str(e)}")
    except Exception as e:
        logger.error(f"Ошибка при добавлении документа: {sanitize_log_input(str(e))}")
        raise HTTPException(status_code=500, detail="Ошибка при добавлении документа")


@router.get("/")
async def get_documents(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    collection: str = Query(None),
    db=Depends(get_database)
):
    """Оптимизированное получение документов с кэшированием"""
    try:
        # Валидация параметров
        page, size = validate_page_params(page, size, settings.max_page_size)
        
        # Проверка кэша
        cache_key = cache_key_for_documents(page, size, collection)
        cached_result = cache.get(cache_key)
        if cached_result:
            return cached_result
        
        # Оптимизированный запрос (документы + подсчет в одном запросе)
        query = OptimizedQueries.get_documents_with_count(page, size, collection)
        bind_vars = {}
        if collection:
            bind_vars['collection'] = collection
        
        cursor = db.aql.execute(query, bind_vars=bind_vars)
        result = list(cursor)[0]
        
        response = {
            "documents": result['documents'],
            "total": result['total'],
            "page": result['page'],
            "size": result['size'],
            "pages": (result['total'] + size - 1) // size
        }
        
        # Кэширование на 2 минуты
        cache.set(cache_key, response, ttl=120)
        
        return response
        
    except (ValidationException, DatabaseException) as e:
        return ErrorHandler.handle_exception(e)
    except Exception as e:
        logger.error(f"Ошибка при получении документов: {sanitize_log_input(str(e))}")
        return ErrorHandler.handle_exception(e)
