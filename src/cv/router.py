from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, Path
from sqlalchemy.orm import Session

from src.database import get_db
from src.cv.schemas import (
    DocumentUploadResponse, 
    DocumentType, 
    DocumentListResponse, 
    EvaluationRequest,
    EvaluationResponse,
    EvaluationResult,
    EvaluationListResponse
)
from src.cv.services import (
    upload_document, 
    list_documents, 
    start_evaluation,
    get_evaluation_result,
    list_evaluations
)
from src.cv.exceptions import (
    InvalidFileTypeError, 
    DocumentNotFoundError,
    EvaluationNotFoundError
)

router = APIRouter(prefix="/cv", tags=["cv"])

@router.post("/upload", response_model=DocumentUploadResponse, status_code=201)
def upload_document_endpoint(
    file: UploadFile = File(..., description="The PDF document to upload"),
    type: DocumentType = Form(..., description="Type of the document (CV or Project Report)"),
    name: str = Form(None, description="Optional custom name for the document"),
    db: Session = Depends(get_db)
) -> DocumentUploadResponse:
    """
    Upload a single document (CV or Project Report).
    
    This endpoint accepts a single PDF file, its type, and an optional name.
    It stores the file and returns its metadata, including a unique ID.
    """
    try:
        document_data = upload_document(
            db=db,
            file=file,
            document_type=type,
            custom_name=name
        )
        
        return DocumentUploadResponse(**document_data)
        
    except InvalidFileTypeError as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {str(e)}")

@router.get("/upload", response_model=DocumentListResponse)
def list_documents_endpoint(
    db: Session = Depends(get_db)
) -> DocumentListResponse:
    """
    List all uploaded documents.
    
    Returns a list of all documents with their metadata.
    """
    try:
        documents = list_documents(db)
        return DocumentListResponse(documents=documents, count=len(documents))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve documents: {str(e)}")

@router.post("/evaluate", response_model=EvaluationResponse, status_code=202)
def evaluate_endpoint(
    request: EvaluationRequest,
    db: Session = Depends(get_db)
) -> EvaluationResponse:
    """
    Start an evaluation of a candidate's CV and project report.
    
    This endpoint triggers an asynchronous evaluation pipeline and returns a job ID
    to track the evaluation process.
    """
    try:
        result = start_evaluation(
            db=db,
            job_title=request.job_title,
            cv_id=request.cv_id,
            project_report_id=request.project_report_id
        )
        
        return EvaluationResponse(**result)
        
    except DocumentNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start evaluation: {str(e)}")

@router.get("/result/{evaluation_id}", response_model=EvaluationResult)
def get_result_endpoint(
    evaluation_id: str = Path(..., description="ID of the evaluation to retrieve"),
    db: Session = Depends(get_db)
) -> EvaluationResult:
    """
    Get the result of an evaluation.
    
    This endpoint returns the status and result of an evaluation job.
    """
    try:
        result = get_evaluation_result(db, evaluation_id)
        return result
    except EvaluationNotFoundError as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve evaluation result: {str(e)}")

@router.get("/result", response_model=EvaluationListResponse)
def list_evaluations_endpoint(
    db: Session = Depends(get_db)
) -> EvaluationListResponse:
    """
    List all evaluations with their current status.
    
    Returns a list of all evaluations, including their status, job title,
    and result metrics (if completed).
    """
    try:
        result = list_evaluations(db)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list evaluations: {str(e)}")