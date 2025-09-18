"""
Оптимизированные AQL запросы для высокой производительности
"""
from typing import List, Dict, Any, Optional
from config.settings import settings
from utils.security import security


class OptimizedQueries:
    """Оптимизированные AQL запросы"""
    
    @staticmethod
    def search_documents_fulltext(search_text: str, limit: int = None) -> str:
        """Полнотекстовый поиск с использованием индексов"""
        limit = limit or settings.max_results
        
        # Используем bind parameters вместо f-string для безопасности
        return """
        FOR doc IN FULLTEXT(documents, "content,title", @search_text)
        SORT BM25(doc) DESC
        LIMIT @limit
        RETURN {
            _key: doc._key,
            title: doc.title,
            content: doc.content,
            score: BM25(doc),
            created_at: doc.created_at
        }
        """
    
    @staticmethod
    def search_documents_vector(embedding: List[float], threshold: float = None) -> str:
        """Векторный поиск с оптимизацией"""
        return """
        FOR doc IN documents
        FILTER doc.embedding != null
        LET similarity = COSINE_SIMILARITY(@embedding, doc.embedding)
        FILTER similarity >= @threshold
        SORT similarity DESC
        LIMIT @max_results
        RETURN {
            _key: doc._key,
            title: doc.title,
            content: doc.content,
            similarity: similarity,
            created_at: doc.created_at
        }
        """
    
    @staticmethod
    def get_documents_paginated() -> str:
        """Пагинированный запрос документов с оптимизацией"""
        return """
        FOR doc IN documents
        FILTER @collection == null OR doc.collection == @collection
        SORT doc.created_at DESC
        LIMIT @offset, @size
        RETURN {
            _key: doc._key,
            title: doc.title,
            content: LENGTH(doc.content) > 200 ? CONCAT(SUBSTRING(doc.content, 0, 200), "...") : doc.content,
            collection: doc.collection,
            created_at: doc.created_at
        }
        """
    
    @staticmethod
    def count_documents() -> str:
        """Подсчет документов с оптимизацией"""
        return """
        FOR doc IN documents
        FILTER @collection == null OR doc.collection == @collection
        COLLECT WITH COUNT INTO length
        RETURN length
        """
    
    @staticmethod
    def get_documents_with_count() -> str:
        """Получение документов и подсчет в одном запросе"""
        return """
        LET total = (
            FOR doc IN documents
            FILTER @collection == null OR doc.collection == @collection
            COLLECT WITH COUNT INTO length
            RETURN length
        )[0]
        
        LET docs = (
            FOR doc IN documents
            FILTER @collection == null OR doc.collection == @collection
            SORT doc.created_at DESC
            LIMIT @offset, @size
            RETURN {
                _key: doc._key,
                title: doc.title,
                content: LENGTH(doc.content) > 200 ? CONCAT(SUBSTRING(doc.content, 0, 200), "...") : doc.content,
                collection: doc.collection,
                created_at: doc.created_at
            }
        )
        
        RETURN {
            documents: docs,
            total: total,
            page: @page,
            size: @size
        }
        """
    
    @staticmethod
    def get_recent_documents() -> str:
        """Получение последних документов с кэшированием"""
        return """
        FOR doc IN documents
        SORT doc.created_at DESC
        LIMIT @limit
        RETURN {
            _key: doc._key,
            title: doc.title,
            content: LENGTH(doc.content) > 100 ? CONCAT(SUBSTRING(doc.content, 0, 100), "...") : doc.content,
            created_at: doc.created_at
        }
        """
    
    @staticmethod
    def batch_insert_documents() -> str:
        """Батчевая вставка документов"""
        return """
        FOR doc IN @documents
        INSERT doc INTO documents
        RETURN NEW
        """
    
    @staticmethod
    def update_document_embedding() -> str:
        """Обновление эмбеддинга документа"""
        return """
        UPDATE @key WITH {
            embedding: @embedding,
            updated_at: @updated_at
        } IN documents
        RETURN NEW
        """