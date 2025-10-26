from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum
from datetime import datetime

class DocumentType(str, Enum):
    CV = "CV"
    PROJECT_REPORT = "Project Report"

class DocumentUploadResponse(BaseModel):
    id: str
    name: str
    type: DocumentType
    message: str = "Document uploaded successfully"

class DocumentResponse(BaseModel):
    id: str
    name: str
    type: DocumentType
    original_filename: str
    created_at: datetime
    updated_at: datetime

class DocumentListResponse(BaseModel):
    documents: List[DocumentResponse]
    count: int

class EvaluationRequest(BaseModel):
    job_title: str = Field(..., description="Job title for evaluation")
    cv_id: str = Field(..., description="ID of the CV document")
    project_report_id: str = Field(..., description="ID of the project report document")

class EvaluationResponse(BaseModel):
    id: str
    status: str
    message: str = "Evaluation job queued successfully"

class EvaluationResult(BaseModel):
    id: str
    status: str
    result: Optional[Dict[str, Any]] = None

class ScoringRubricResponse(BaseModel):
    id: str
    name: str
    type: str
    weight: float
    description: Optional[str]
    min_value: float
    max_value: float
    created_at: datetime
    updated_at: datetime

class EvaluationStatus(str, Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class EvaluationListItem(BaseModel):
    id: str
    job_title: str
    status: EvaluationStatus
    cv_id: str
    project_report_id: str
    cv_match_rate: Optional[float] = None
    project_score: Optional[float] = None
    created_at: datetime
    updated_at: datetime

class EvaluationListResponse(BaseModel):
    evaluations: List[EvaluationListItem]
    count: int