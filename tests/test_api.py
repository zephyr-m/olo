"""Тесты API endpoints"""
import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


class TestHealthAPI:
    def test_health_endpoint(self):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "version" in data


class TestChatAPI:
    def test_chat_endpoint(self):
        response = client.post("/chat", json={
            "message": "привет",
            "user_id": "test"
        })
        assert response.status_code == 200
        data = response.json()
        assert "response" in data
        assert "sources" in data
        assert "tokens" in data
        assert "cost" in data

    def test_chat_invalid_data(self):
        response = client.post("/chat", json={})
        assert response.status_code == 422


class TestDocumentsAPI:
    def test_create_document(self):
        response = client.post("/documents", json={
            "title": "Test Doc",
            "content": "Test content",
            "collection": "test"
        })
        assert response.status_code == 200

    def test_get_documents(self):
        response = client.get("/documents")
        assert response.status_code == 200
        data = response.json()
        assert "documents" in data


class TestEmbeddingsAPI:
    def test_generate_embedding(self):
        response = client.post("/embeddings/generate", json={
            "text": "test text"
        })
        assert response.status_code == 200
        data = response.json()
        assert "embedding" in data
        assert "dimension" in data

    def test_similarity(self):
        response = client.post("/embeddings/similarity", json={
            "text1": "hello",
            "text2": "hi"
        })
        assert response.status_code == 200
        data = response.json()
        assert "similarity" in data
        assert 0 <= data["similarity"] <= 1