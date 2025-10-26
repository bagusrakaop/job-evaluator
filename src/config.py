from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    DATABASE_URL: str  
    UPLOAD_DIR: str = "uploads"
    PDF_DOCS_DIR: str = "pdf-docs"

    CELERY_BROKER_URL: str
    CELERY_RESULT_BACKEND: str

    LLM_API_KEY: str
    LLM_BASE_URL: str
    LLM_MODEL: str = "openai/gpt-oss-120b"

    QDRANT_BASE_URL: str
    QDRANT_COLLECTION_NAME: str = "documents"

    EMBEDDING_MODEL: str = "jina-embeddings-v3"
    EMBEDDING_API_URL: str
    EMBEDDING_API_KEY: str
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()