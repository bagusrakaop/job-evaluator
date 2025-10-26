import uuid
from typing import List, Dict, Any
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
from src.config import settings
from src.embeddings.jina_embeddings import JinaEmbeddings

class QdrantStore:
    def __init__(self):
        self.client = QdrantClient(url=settings.QDRANT_BASE_URL)
        self.embeddings = JinaEmbeddings()
        self.embedding_dim = 1024  
    
    def create_collection(self, collection_name: str):
        if not self.client.collection_exists(collection_name):
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=self.embedding_dim, distance=Distance.COSINE)
            )
    
    def clear_collection(self, collection_name: str, source_filter: str = None):
        if not self.client.collection_exists(collection_name):
            print(f"Collection {collection_name} does not exist, skipping clear")
            return
            
        if source_filter:
            self.client.delete(
                collection_name=collection_name,
                points_selector=Filter(
                    must=[
                        FieldCondition(
                            key="source",
                            match=MatchValue(value=source_filter)
                        )
                    ]
                )
            )
        else:
            try:
                self.client.delete_collection(collection_name=collection_name)
                print(f"Deleted collection: {collection_name}")
            except Exception as e:
                print(f"Note: Could not delete collection {collection_name}: {e}")
            
            self.create_collection(collection_name)
    
    def ingest_document(self, collection_name: str, text: str, source: str, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.create_collection(collection_name)
        
        self.clear_collection(collection_name, source)
        
        chunks = []
        for i in range(0, len(text), chunk_size - chunk_overlap):
            chunk = text[i:i + chunk_size]
            if chunk.strip():
                chunks.append(chunk)
        
        if not chunks:
            return 0
        
        embeddings = self.embeddings.embed_texts(chunks)
        
        points = []
        for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
            point_id = str(uuid.uuid4())
            points.append(PointStruct(
                id=point_id,
                vector=embedding,
                payload={
                    "text": chunk,
                    "source": source,
                    "chunk_index": i
                }
            ))
        
        self.client.upsert(collection_name=collection_name, points=points)
        
        return len(points)
    
    def search(self, collection_name: str, query: str, limit: int = 5, score_threshold: float = 0.5) -> List[Dict[str, Any]]:
        query_embedding = self.embeddings.embed_query(query)

        search_result = self.client.search(
            collection_name=collection_name,
            query_vector=query_embedding,
            limit=limit,
            score_threshold=score_threshold,
            with_payload=True
        )
        
        results = []
        for hit in search_result:
            results.append({
                "text": hit.payload.get("text", ""),
                "source": hit.payload.get("source", ""),
                "score": hit.score,
                "chunk_index": hit.payload.get("chunk_index", 0)
            })
        
        return results