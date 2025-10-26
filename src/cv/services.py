import os
from typing import Dict, Any, List
from fastapi import UploadFile
from sqlalchemy.orm import Session
from sqlalchemy import select

from src.config import settings
from src.cv.models import Document, Evaluation
from src.cv.schemas import DocumentType, DocumentResponse, EvaluationResult, EvaluationListItem, EvaluationListResponse
from src.cv.utils import generate_file_id, get_file_hash, validate_pdf_file, save_upload_file
from src.cv.exceptions import InvalidFileTypeError, DocumentUploadError, DocumentNotFoundError, EvaluationNotFoundError

def upload_document(
    db: Session,
    file: UploadFile,
    document_type: DocumentType,
    custom_name: str = None
) -> Dict[str, Any]:
    if not validate_pdf_file(file):
        raise InvalidFileTypeError()
    
    document_id = generate_file_id()
    file_hash = get_file_hash(file.file)
    file_extension = os.path.splitext(file.filename)[1]
    file_name = f"{document_id}{file_extension}"
    file_path = os.path.join(settings.UPLOAD_DIR, file_name)
    
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    
    try:
        save_upload_file(file, file_path)
        
        document = Document(
            id=document_id,
            name=custom_name or file.filename,
            type=document_type.value,
            file_path=file_path,
            file_hash=file_hash,
            original_filename=file.filename
        )
        
        db.add(document)
        db.commit()
        db.refresh(document) 
        
        return {
            "id": str(document.id),
            "name": document.name,
            "type": document.type
        }
        
    except Exception as e:
        db.rollback()
        if os.path.exists(file_path):
            os.remove(file_path)
        raise DocumentUploadError(f"Failed to upload document: {str(e)}")

def list_documents(db: Session) -> List[DocumentResponse]:
    query = select(Document).order_by(Document.created_at.desc())
    result = db.execute(query)
    documents = result.scalars().all()
    
    return [
        DocumentResponse(
            id=str(doc.id),
            name=doc.name,
            type=doc.type,
            original_filename=doc.original_filename,
            created_at=doc.created_at,
            updated_at=doc.updated_at
        )
        for doc in documents
    ]

def get_document_by_id(db: Session, document_id: str) -> Document:
    query = select(Document).where(Document.id == document_id)
    result = db.execute(query)
    document = result.scalar_one_or_none()
    
    if not document:
        raise DocumentNotFoundError(f"Document with ID {document_id} not found")
    
    return document

def start_evaluation(
    db: Session,
    job_title: str,
    cv_id: str,
    project_report_id: str
) -> Dict[str, Any]:
    cv_doc = get_document_by_id(db, cv_id)
    project_doc = get_document_by_id(db, project_report_id)
    
    from src.cv.tasks import evaluate_candidate
    task = evaluate_candidate.delay(job_title, str(cv_doc.id), str(project_doc.id))
    
    evaluation = Evaluation(
        id=str(task.id),
        job_title=job_title,
        cv_id=cv_doc.id,
        project_report_id=project_doc.id,
        status="queued"
    )
    db.add(evaluation)
    db.commit()
    
    return {
        "id": str(task.id),
        "status": "queued"
    }


def get_evaluation_result(
    db: Session,
    evaluation_id: str
) -> EvaluationResult:
    query = select(Evaluation).where(Evaluation.id == evaluation_id)
    result = db.execute(query)
    evaluation = result.scalar_one_or_none()
    
    if not evaluation:
        raise EvaluationNotFoundError(f"Evaluation with ID {evaluation_id} not found")
    
    if evaluation.status == "completed":
        return EvaluationResult(
            id=str(evaluation.id),
            status=evaluation.status,
            result={
                "cv_match_rate": evaluation.cv_match_rate,
                "cv_feedback": evaluation.cv_feedback,
                "project_score": evaluation.project_score,
                "project_feedback": evaluation.project_feedback,
                "overall_summary": evaluation.overall_summary
            }
        )
    
    if evaluation.status in ["queued", "processing"]:
        from src.celery_app import app
        
        task_result = app.AsyncResult(evaluation_id)
        
        if task_result.state == "PENDING":
            status = "queued"
        elif task_result.state == "PROGRESS":
            status = "processing"
        elif task_result.state == "SUCCESS":
            result_data = task_result.get()
            evaluation.cv_match_rate = result_data["result"]["cv_match_rate"]
            evaluation.cv_feedback = result_data["result"]["cv_feedback"]
            evaluation.project_score = result_data["result"]["project_score"]
            evaluation.project_feedback = result_data["result"]["project_feedback"]
            evaluation.overall_summary = result_data["result"]["overall_summary"]
            evaluation.status = "completed"
            db.commit()
            
            return EvaluationResult(
                id=str(evaluation.id),
                status=evaluation.status,
                result=result_data["result"]
            )
        elif task_result.state == "FAILURE":
            evaluation.status = "failed"
            db.commit()
            status = "failed"
        else:
            status = evaluation.status
        
        return EvaluationResult(
            id=str(evaluation.id),
            status=status
        )
    
    return EvaluationResult(
        id=str(evaluation.id),
        status=evaluation.status
    )


def list_evaluations(db: Session) -> EvaluationListResponse:
    query = select(Evaluation).order_by(Evaluation.created_at.desc())
    result = db.execute(query)
    evaluations = result.scalars().all()
    
    evaluation_items = [
        EvaluationListItem(
            id=str(eval.id),
            job_title=eval.job_title,
            status=eval.status,
            cv_id=str(eval.cv_id),
            project_report_id=str(eval.project_report_id),
            cv_match_rate=eval.cv_match_rate,
            project_score=eval.project_score,
            created_at=eval.created_at,
            updated_at=eval.updated_at
        )
        for eval in evaluations
    ]
    
    return EvaluationListResponse(
        evaluations=evaluation_items,
        count=len(evaluation_items)
    )