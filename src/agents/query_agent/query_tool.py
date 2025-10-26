from src.embeddings.qdrant_store import QdrantStore

class QdrantSearchTool:
    def __init__(self):
        self.qdrant_store = QdrantStore()
    
    def search_job_descriptions(self, query: str, limit: int = 3) -> str:
        """Search job descriptions in vectordb based on a query"""
        try:
            results = self.qdrant_store.search("job_descriptions", query, limit=limit)
            
            if not results:
                return "No relevant job descriptions found."
            
            context = "Relevant job description:\n\n"
            for i, result in enumerate(results, 1):
                context += f"{i}. {result['text']}\n\n"
            
            return context.strip()
        except Exception as e:
            return f"Error searching job descriptions: {str(e)}"
    
    def search_case_studies(self, query: str, limit: int = 3) -> str:
        """Search case studies in vectordb based on a query"""
        try:
            results = self.qdrant_store.search("case_studies", query, limit=limit)
            
            if not results:
                return "No relevant case studies found."
            
            context = "Relevant case study:\n\n"
            for i, result in enumerate(results, 1):
                context += f"{i}. {result['text']}\n\n"
            
            return context.strip()
        except Exception as e:
            return f"Error searching case studies: {str(e)}"