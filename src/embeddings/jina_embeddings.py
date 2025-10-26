import httpx
from typing import List
from src.config import settings

class JinaEmbeddings:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or settings.EMBEDDING_API_KEY
        self.base_url = settings.EMBEDDING_API_URL
        self._client = None
    
    def _get_client(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(timeout=30.0)
        return self._client
    
    def embed_texts(self, texts: List[str], task: str = "retrieval.passage") -> List[List[float]]:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "jina-embeddings-v3",
            "task": task,
            "input": texts,
            "late_chunking": True
        }
        
        try:
            client = self._get_client()
            response = client.post(self.base_url, headers=headers, json=data)
            response.raise_for_status()
            
            result = response.json()
            embeddings = [item["embedding"] for item in result["data"]]
            return embeddings
        except httpx.HTTPError as e:
            raise Exception(f"Failed to generate embeddings: {str(e)}")
    
    def embed_query(self, query: str) -> List[float]:
        embeddings = self.embed_texts([query], task="retrieval.query")
        return embeddings[0] if embeddings else []
    
    def close(self):
        if self._client:
            self._client.close()
            self._client = None
    
    def __del__(self):
        self.close()