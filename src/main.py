from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.cv.router import router as cv_router
from src.config import settings
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up application...")
    
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    logger.info(f"Upload directory created/verified at: {settings.UPLOAD_DIR}")
    
    try:
        from sqlalchemy import text
        from src.database import engine
        
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        logger.info("Database connection test successful")
    except Exception as e:
        logger.error(f"Database connection test failed: {e}")
        raise
    
    try:
        from src.ingestion_service import DocumentIngestionService
        from src.database import SessionLocal

        ingestion_service = DocumentIngestionService()
        db = SessionLocal()

        ingestion_service.ingest_all(db)

        db.close()
        logger.info("Document ingestion completed successfully")
    except Exception as e:
        logger.error(f"Failed to ingest documents: {e}")
    
    logger.info("Application startup complete")
    
    yield
    
    logger.info("Shutting down application...")
    logger.info("Application shutdown complete")

app = FastAPI(
    title="Job Application Evaluation System",
    description="A backend service for automated job application screening",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],           
    allow_credentials=True,
    allow_methods=["POST", "OPTIONS", "GET"],
    allow_headers=["*"],
)

app.include_router(cv_router)

@app.get("/")
async def root():
    return {"message": "Job Application Evaluation System API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}