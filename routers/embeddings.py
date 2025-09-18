"""Роутеры для работы с эмбеддингами"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, validator
from services.embedding_service import embedding_service
from utils.validators import validate_text_input
from utils.error_handler import ErrorHandler
from utils.exceptions import ValidationException, EmbeddingException
from typing import List

router = APIRouter(tags=["embeddings"])


class EmbeddingRequest(BaseModel):
    text: str = Field(min_length=1, max_length=10000)
    
    @validator('text')
    def validate_text(cls, v):
        return validate_text_input(v)


class EmbeddingResponse(BaseModel):
    embedding: List[float]
    dimension: int


class SimilarityRequest(BaseModel):
    text1: str = Field(min_length=1, max_length=10000)
    text2: str = Field(min_length=1, max_length=10000)
    
    @validator('text1', 'text2')
    def validate_texts(cls, v):
        return validate_text_input(v)


class SimilarityResponse(BaseModel):
    similarity: float


@router.post("/embeddings/generate", response_model=EmbeddingResponse)
async def generate_embedding(request: EmbeddingRequest):
    """Генерация эмбеддинга для текста"""
    try:
        embedding = embedding_service.generate_embedding(request.text)
        if not embedding:
            raise EmbeddingException("Failed to generate embedding")
        
        return EmbeddingResponse(
            embedding=embedding,
            dimension=len(embedding)
        )
    except (ValidationException, EmbeddingException) as e:
        return ErrorHandler.handle_exception(e)
    except Exception as e:
        return ErrorHandler.handle_exception(e)


@router.post("/embeddings/similarity", response_model=SimilarityResponse)
async def calculate_similarity(request: SimilarityRequest):
    """Вычисление сходства между двумя текстами"""
    try:
        emb1 = embedding_service.generate_embedding(request.text1)
        emb2 = embedding_service.generate_embedding(request.text2)
        
        if not emb1 or not emb2:
            raise EmbeddingException("Failed to generate embeddings for similarity calculation")
        
        similarity = embedding_service.cosine_similarity(emb1, emb2)
        
        return SimilarityResponse(similarity=similarity)
    except (ValidationException, EmbeddingException) as e:
        return ErrorHandler.handle_exception(e)
    except Exception as e:
        return ErrorHandler.handle_exception(e)