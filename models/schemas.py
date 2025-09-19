"""Pydantic модели для API"""
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, field_validator
from datetime import datetime


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    user_id: str = Field(default="default", min_length=1, max_length=100)
    model: str = Field(default="gemini-2.5-flash")
    
    @field_validator('model')
    @classmethod
    def validate_model(cls, v):
        from config.settings import MODEL_PRICING
        if v not in MODEL_PRICING:
            raise ValueError(f'Модель {v} не поддерживается')
        return v


class DocumentRequest(BaseModel):
    content: str = Field(..., min_length=1)
    title: str = Field(default="", max_length=200)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class ChatResponse(BaseModel):
    response: str
    sources: List[str] = Field(default_factory=list)
    tokens: Dict[str, Any] = Field(default_factory=dict)
    cost: Dict[str, Any] = Field(default_factory=dict)


class HealthResponse(BaseModel):
    status: str
    version: str
    services: Dict[str, str]


class DocumentResponse(BaseModel):
    status: str
    message: str
    document_id: str
    document_key: str


class TokenInfo(BaseModel):
    input: int
    output: int
    total: int
    model: str


class CostInfo(BaseModel):
    input_cost: float
    output_cost: float
    total_cost: float
    model_name: str