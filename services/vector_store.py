"""Vector storage service using ChromaDB"""
import chromadb
import logging
from typing import List, Dict, Any, Optional
import uuid
from config.settings import settings

logger = logging.getLogger(__name__)


class ChromaVectorStore:
    """Vector store using ChromaDB for context storage"""

    def __init__(self, collection_name: str = "documents"):
        """Initialize ChromaDB client and collection"""
        try:
            self.client = chromadb.PersistentClient(path="./chroma_db")
            self.collection_name = collection_name
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={"description": "RAG document embeddings"}
            )
            logger.info(f"ChromaDB vector store initialized with collection: {collection_name}")
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            raise

    def add_documents(self, documents: List[Dict[str, Any]], embeddings: List[List[float]]) -> List[str]:
        """Add documents with their embeddings to the vector store"""
        try:
            ids = [str(uuid.uuid4()) for _ in documents]
            texts = [doc.get('content', '') for doc in documents]
            metadatas = [doc.get('metadata', {}) for doc in documents]

            self.collection.add(
                embeddings=embeddings,
                documents=texts,
                metadatas=metadatas,
                ids=ids
            )

            logger.info(f"Added {len(documents)} documents to ChromaDB")
            return ids

        except Exception as e:
            logger.error(f"Error adding documents to ChromaDB: {e}")
            return []

    def search_similar(self, query_embedding: List[float],
                      n_results: int = settings.max_results) -> List[Dict[str, Any]]:
        """Search for similar documents using vector similarity"""
        try:
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                include=['documents', 'metadatas', 'distances']
            )

            # Format results
            found_docs = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    found_docs.append({
                        'content': doc,
                        'metadata': results['metadatas'][0][i] if results['metadatas'][0] else {},
                        'distance': results['distances'][0][i] if results['distances'][0] else 0,
                        'similarity': 1 - (results['distances'][0][i] if results['distances'][0] else 0)
                    })

                # Sort by similarity (higher is better)
                found_docs.sort(key=lambda x: x['similarity'], reverse=True)

            return found_docs

        except Exception as e:
            logger.error(f"Error searching documents in ChromaDB: {e}")
            return []

    def delete_documents(self, doc_ids: List[str]) -> bool:
        """Delete documents by their IDs"""
        try:
            self.collection.delete(ids=doc_ids)
            logger.info(f"Deleted {len(doc_ids)} documents from ChromaDB")
            return True
        except Exception as e:
            logger.error(f"Error deleting documents from ChromaDB: {e}")
            return False

    def get_document_count(self) -> int:
        """Get the number of documents in the collection"""
        try:
            return self.collection.count()
        except Exception as e:
            logger.error(f"Error getting document count from ChromaDB: {e}")
            return 0

    def list_collections(self) -> List[str]:
        """List all available collections"""
        try:
            collections = self.client.list_collections()
            return [col.name for col in collections]
        except Exception as e:
            logger.error(f"Error listing collections from ChromaDB: {e}")
            return []


# Global instance
vector_store = ChromaVectorStore()
