"""Роутеры для документов"""
from fastapi import APIRouter, HTTPException, Depends
from arango.exceptions import ArangoError
from models.schemas import DocumentRequest, DocumentResponse
from database.connection import db_manager
from utils.helpers import get_utc_now, sanitize_log_input
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/documents", tags=["documents"])


def get_database():
    """Dependency для проверки БД"""
    if not db_manager.get_database():
        raise HTTPException(status_code=503, detail="ArangoDB недоступна")
    return db_manager.get_database()


@router.post("/", response_model=DocumentResponse)
async def add_document(request: DocumentRequest, db=Depends(get_database)):
    """Добавление документов в базу знаний"""
    try:
        document_data = {
            "title": request.title,
            "content": request.content,
            "metadata": request.metadata,
            "created_at": get_utc_now().isoformat(),
            "updated_at": get_utc_now().isoformat()
        }
        
        collection = db.collection('documents')
        result = collection.insert(document_data)
        
        logger.info(f"Документ сохранён: {sanitize_log_input(request.title)} с ID: {result['_key']}")
        
        return DocumentResponse(
            status="success",
            message=f"Документ '{request.title}' добавлен в базу знаний",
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
async def get_documents(limit: int = 10, offset: int = 0, db=Depends(get_database)):
    """Получение списка документов с пагинацией"""
    try:
        query = """
        FOR doc IN documents
            LIMIT @offset, @limit
            RETURN {
                id: doc._key,
                title: doc.title,
                content: SUBSTRING(doc.content, 0, 150),
                created_at: doc.created_at,
                metadata: doc.metadata
            }
        """
        
        cursor = db.aql.execute(query, bind_vars={'limit': limit, 'offset': offset})
        documents = list(cursor)
        
        count_query = "RETURN LENGTH(documents)"
        total_cursor = db.aql.execute(count_query)
        total_count = list(total_cursor)[0]
        
        return {
            "documents": documents,
            "total": total_count,
            "limit": limit,
            "offset": offset
        }
        
    except ArangoError as e:
        logger.error(f"ArangoDB ошибка при получении документов: {sanitize_log_input(str(e))}")
        raise HTTPException(status_code=500, detail=f"ArangoDB ошибка: {str(e)}")
    except Exception as e:
        logger.error(f"Ошибка при получении документов: {sanitize_log_input(str(e))}")
        raise HTTPException(status_code=500, detail="Ошибка при получении документов")