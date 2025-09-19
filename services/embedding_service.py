"""Сервис для работы с векторными эмбеддингами"""
import logging
import numpy as np
from typing import List, Dict, Any, Optional
import google.generativeai as genai
from config.settings import settings

logger = logging.getLogger(__name__)

# Import ChromaDB vector store
from services.vector_store import vector_store


class EmbeddingService:
    """Сервис для генерации и работы с эмбеддингами"""
    
    def __init__(self):
        self.model_name = "models/text-embedding-004"
        
        # Настройка Google Generative AI
        if settings.gemini_api_key:
            genai.configure(api_key=settings.gemini_api_key)
            logger.info("Google Generative AI настроен с API ключом")
        else:
            logger.warning("GEMINI_API_KEY не найден в настройках")
        
    def generate_embedding(self, text: str) -> Optional[List[float]]:
        """Генерация эмбеддинга для текста"""
        try:
            result = genai.embed_content(
                model=self.model_name,
                content=text,
                task_type="retrieval_document"
            )
            return result['embedding']
        except Exception as e:
            logger.error(f"Ошибка генерации эмбеддинга: {e}")
            return None
    
    def generate_query_embedding(self, query: str) -> Optional[List[float]]:
        """Генерация эмбеддинга для поискового запроса"""
        try:
            result = genai.embed_content(
                model=self.model_name,
                content=query,
                task_type="retrieval_query"
            )
            return result['embedding']
        except Exception as e:
            logger.error(f"Ошибка генерации эмбеддинга запроса: {e}")
            return None

    def add_document_to_store(self, document: Dict[str, Any]) -> Optional[str]:
        """Добавить документ в векторное хранилище"""
        try:
            text = document.get('content', '')
            if not text:
                logger.warning("Пустой текст документа, пропускаем")
                return None

            embedding = self.generate_embedding(text)
            if not embedding:
                logger.error("Не удалось сгенерировать эмбеддинг для документа")
                return None

            doc_ids = vector_store.add_documents([document], [embedding])
            return doc_ids[0] if doc_ids else None

        except Exception as e:
            logger.error(f"Ошибка добавления документа в хранилище: {e}")
            return None

    def search_documents_in_store(self, query_embedding: List[float],
                                limit: int = 5) -> List[Dict[str, Any]]:
        """Поиск документов в векторном хранилище"""
        try:
            if not query_embedding:
                return []

            results = vector_store.search_similar(query_embedding, limit)
            return results
        except Exception as e:
            logger.error(f"Ошибка поиска в хранилище: {e}")
            return []
    
    def cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Вычисление косинусного сходства между векторами"""
        try:
            a = np.array(vec1)
            b = np.array(vec2)
            return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))
        except Exception as e:
            logger.error(f"Ошибка вычисления сходства: {e}")
            return 0.0
    
    def find_similar_documents(self, query_embedding: List[float], 
                             documents: List[Dict], limit: int = 5) -> List[Dict]:
        """Поиск похожих документов по эмбеддингу"""
        if not query_embedding or not documents:
            return []
        
        similarities = []
        for doc in documents:
            if 'embedding' not in doc or not doc['embedding']:
                continue
                
            similarity = self.cosine_similarity(query_embedding, doc['embedding'])
            similarities.append({
                **doc,
                'similarity': similarity
            })
        
        # Сортировка по убыванию сходства
        similarities.sort(key=lambda x: x['similarity'], reverse=True)
        return similarities[:limit]


# Глобальный экземпляр
embedding_service = EmbeddingService()
