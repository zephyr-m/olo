"""Роутеры для работы с эмбеддингами"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from services.embedding_service import embedding_service
from typing import List

router = APIRouter(tags=["embeddings"])


class EmbeddingRequest(BaseModel):
    text: str


class EmbeddingResponse(BaseModel):
    embedding: List[float]
    dimension: int


class SimilarityRequest(BaseModel):
    text1: str
    text2: str


class SimilarityResponse(BaseModel):
    similarity: float


@router.post("/embeddings/generate", response_model=EmbeddingResponse)
async def generate_embedding(request: EmbeddingRequest):
    """Генерация эмбеддинга для текста"""
    try:
        embedding = embedding_service.generate_embedding(request.text)
        if not embedding:
            raise HTTPException(status_code=500, detail="Не удалось сгенерировать эмбеддинг")
        
        return EmbeddingResponse(
            embedding=embedding,
            dimension=len(embedding)
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка: {str(e)}")


@router.post("/embeddings/similarity", response_model=SimilarityResponse)
async def calculate_similarity(request: SimilarityRequest):
    """Вычисление сходства между двумя текстами"""
    try:
        emb1 = embedding_service.generate_embedding(request.text1)
        emb2 = embedding_service.generate_embedding(request.text2)
        
        if not emb1 or not emb2:
            raise HTTPException(status_code=500, detail="Не удалось сгенерировать эмбеддинги")
        
        similarity = embedding_service.cosine_similarity(emb1, emb2)
        
        return SimilarityResponse(similarity=similarity)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка: {str(e)}")