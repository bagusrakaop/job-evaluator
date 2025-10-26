import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, Text, Float, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from src.database import Base

class Document(Base):
    __tablename__ = "documents"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    type = Column(String(50), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_hash = Column(String(64), nullable=False)
    original_filename = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    cv_evaluations = relationship("Evaluation", foreign_keys="Evaluation.cv_id", back_populates="cv_document")
    project_evaluations = relationship("Evaluation", foreign_keys="Evaluation.project_report_id", back_populates="project_document")

class ScoringRubric(Base):
    __tablename__ = "scoring_rubrics"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    type = Column(String(50), nullable=False)  # "CV" or "Project Report"
    weight = Column(Float, nullable=False)
    description = Column(Text, nullable=True)
    min_value = Column(Float, nullable=False)
    max_value = Column(Float, nullable=False)
    
    final_rubric_id = Column(UUID(as_uuid=True), ForeignKey("final_scoring_rubrics.id"), nullable=False)
    final_rubric = relationship("FinalScoringRubric", back_populates="scoring_rubrics")
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

class FinalScoringRubric(Base):
    __tablename__ = "final_scoring_rubrics"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    type = Column(String(50), nullable=False)  # "CV" or "Project Report"
    final_min_range = Column(Float, nullable=False, default=0.0)
    final_max_range = Column(Float, nullable=False, default=1.0)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    scoring_rubrics = relationship("ScoringRubric", back_populates="final_rubric")

class Evaluation(Base):
    __tablename__ = "evaluations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_title = Column(String(255), nullable=False)
    status = Column(String(50), nullable=False, default="queued")  # queued, processing, completed, failed
    cv_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=False)
    project_report_id = Column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=False)
    
    cv_match_rate = Column(Float, nullable=True)
    cv_feedback = Column(Text, nullable=True)
    cv_rubric_results = Column(JSON, nullable=True)
    
    project_score = Column(Float, nullable=True)
    project_feedback = Column(Text, nullable=True)
    project_rubric_results = Column(JSON, nullable=True)
    
    overall_summary = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    
    cv_document = relationship("Document", foreign_keys=[cv_id], back_populates="cv_evaluations")
    project_document = relationship("Document", foreign_keys=[project_report_id], back_populates="project_evaluations")