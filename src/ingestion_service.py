import os
import json
from typing import Dict
from sqlalchemy.orm import Session
from src.config import settings
from src.cv.models import ScoringRubric, FinalScoringRubric
from src.cv.utils import extract_text_from_pdf, get_file_hash_from_path
from src.agents.base_agent import configure_dspy
from src.embeddings.qdrant_store import QdrantStore
import dspy

class DocumentIngestionService:
    def __init__(self):
        self.qdrant_store = QdrantStore()
        self.pdf_docs_dir = settings.PDF_DOCS_DIR
        
        self.hash_file_path = os.path.join(self.pdf_docs_dir, ".document_hashes.json")
        self.document_hashes = self.load_document_hashes()
    
    def load_document_hashes(self) -> Dict[str, str]:
        if os.path.exists(self.hash_file_path):
            with open(self.hash_file_path, 'r') as f:
                return json.load(f)
        return {}
    
    def save_document_hashes(self):
        with open(self.hash_file_path, 'w') as f:
            json.dump(self.document_hashes, f)
    
    def has_document_changed(self, file_path: str) -> bool:
        file_name = os.path.basename(file_path)
        current_hash = get_file_hash_from_path(file_path)
        
        if file_name not in self.document_hashes:
            return True
        
        return self.document_hashes[file_name] != current_hash
    
    def update_document_hash(self, file_path: str):
        file_name = os.path.basename(file_path)
        current_hash = get_file_hash_from_path(file_path)
        self.document_hashes[file_name] = current_hash
        self.save_document_hashes()
    
    def ingest_job_descriptions(self):
        job_desc_path = os.path.join(self.pdf_docs_dir, "Job_Description.pdf")
        
        if not self.has_document_changed(job_desc_path):
            print("Job Description PDF hasn't changed, skipping ingestion")
            return
        
        print("Ingesting Job Description PDF")
        
        try:
            text = extract_text_from_pdf(job_desc_path)
            
            if not text.strip():
                print("Warning: No text extracted from Job Description PDF")
                return
            
            num_chunks = self.qdrant_store.ingest_document(
                collection_name="job_descriptions",
                text=text,
                source="Job_Description.pdf",
                chunk_size=1000,
                chunk_overlap=200
            )
            
            self.update_document_hash(job_desc_path)
            
            print(f"Ingested {num_chunks} chunks from Job Description PDF")
            
        except Exception as e:
            print(f"Error ingesting job descriptions: {str(e)}")
            raise
    
    def ingest_case_studies(self):
        case_study_path = os.path.join(self.pdf_docs_dir, "Case_Study_Brief.pdf")
        
        if not self.has_document_changed(case_study_path):
            print("Case Study Brief PDF hasn't changed, skipping ingestion")
            return
        
        print("Ingesting Case Study Brief PDF")
        
        try:
            text = extract_text_from_pdf(case_study_path)
            
            if not text.strip():
                print("Warning: No text extracted from Case Study Brief PDF")
                return
            
            num_chunks = self.qdrant_store.ingest_document(
                collection_name="case_studies",
                text=text,
                source="Case_Study_Brief.pdf",
                chunk_size=1000,
                chunk_overlap=200
            )
            
            self.update_document_hash(case_study_path)
            
            print(f"Ingested {num_chunks} chunks from Case Study Brief PDF")
            
        except Exception as e:
            print(f"Error ingesting case studies: {str(e)}")
            raise
    
    def ingest_scoring_rubrics(self, db: Session):
        rubric_path = os.path.join(self.pdf_docs_dir, "Scoring_Rubric.pdf")
        
        if not self.has_document_changed(rubric_path):
            print("Scoring Rubric PDF hasn't changed, skipping ingestion")
            return
        
        print("Ingesting Scoring Rubric PDF")
        
        try:
            text = extract_text_from_pdf(rubric_path)
            
            if not text.strip():
                print("Warning: No text extracted from Scoring Rubric PDF")
                return
            
            configure_dspy()
            
            class RubricParserSignature(dspy.Signature):
                """Parse a scoring rubric document into structured data.
                
                Extract rubrics and set the 'type' field to either 'CV' or 'Project Report'.
                - Use 'CV' for rubrics related to CV evaluation, resume matching, or candidate assessment
                - Use 'Project Report' for rubrics related to project evaluation, deliverables, or technical implementation
                """
                rubric_text = dspy.InputField(desc="The raw text from a scoring rubric document")
                rubrics = dspy.OutputField(desc="JSON array of rubrics with fields: type (must be 'CV' or 'Project Report'), name, weight (as decimal 0.0-1.0), description, min_value, max_value")
            
            class RubricParser(dspy.Module):
                def __init__(self):
                    super().__init__()
                    self.generate = dspy.ChainOfThought(RubricParserSignature)
                
                def forward(self, rubric_text):
                    prediction = self.generate(rubric_text=rubric_text)
                    try:
                        return json.loads(prediction.rubrics)
                    except json.JSONDecodeError:
                        print(f"Failed to parse rubrics JSON: {prediction.rubrics}")
                        return []
            
            parser = RubricParser()
            rubrics = parser(text)
            
            if not rubrics:
                print("Warning: No rubrics parsed from the document")
                return
            
            db.execute(ScoringRubric.__table__.delete())
            db.execute(FinalScoringRubric.__table__.delete())

            seen_types = set()
            for rubric in rubrics:
                if isinstance(rubric, dict) and rubric.get("type"):
                    seen_types.add(rubric.get("type").strip())

            final_map = {}
            for raw_type in seen_types:
                rubric_type = raw_type
                if rubric_type.lower() in ['cv', 'cv_match', 'cv match', 'resume']:
                    rubric_type = "CV"
                elif rubric_type.lower() in ['project', 'project_deliverable', 'project deliverable', 'project report']:
                    rubric_type = "Project Report"
                else:
                    print(f"Warning: Unknown rubric type '{rubric_type}', defaulting to 'CV'")
                    rubric_type = "CV"

                final_min = None
                final_max = None
                for r in rubrics:
                    if isinstance(r, dict) and r.get("type") and r.get("type").strip().lower() == raw_type.lower():
                        if r.get("final_min_range") is not None:
                            final_min = float(r.get("final_min_range"))
                        if r.get("final_max_range") is not None:
                            final_max = float(r.get("final_max_range"))
                if final_min is None or final_max is None:
                    if rubric_type == "CV":
                        final_min, final_max = 0.0, 1.0
                    else:
                        final_min, final_max = 0.0, 5.0

                db_final = FinalScoringRubric(
                    type=rubric_type,
                    final_min_range=final_min,
                    final_max_range=final_max
                )
                db.add(db_final)
                db.flush()  
                final_map[rubric_type] = db_final

            inserted_count = 0
            for rubric in rubrics:
                if isinstance(rubric, dict):
                    if not rubric.get("name") or not rubric.get("type"):
                        print(f"Skipping invalid rubric: {rubric}")
                        continue

                    rubric_type = rubric.get("type", "").strip()
                    if rubric_type.lower() in ['cv', 'cv_match', 'cv match', 'resume']:
                        rubric_type = "CV"
                    elif rubric_type.lower() in ['project', 'project_deliverable', 'project deliverable', 'project report']:
                        rubric_type = "Project Report"
                    else:
                        rubric_type = "CV"

                    final_rubric = final_map.get(rubric_type)
                    if not final_rubric:
                        final_rubric = FinalScoringRubric(
                            type=rubric_type,
                            final_min_range=0.0,
                            final_max_range=(1.0 if rubric_type == "CV" else 5.0)
                        )
                        db.add(final_rubric)
                        db.flush()

                    db_rubric = ScoringRubric(
                        name=rubric.get("name", ""),
                        type=rubric_type,
                        weight=float(rubric.get("weight", 0.0)),
                        description=rubric.get("description", ""),
                        min_value=float(rubric.get("min_value", 0.0)),
                        max_value=float(rubric.get("max_value", 5.0)),
                        final_rubric_id=final_rubric.id
                    )
                    db.add(db_rubric)
                    inserted_count += 1

            db.commit()
            
            self.update_document_hash(rubric_path)
            
            print(f"Ingested {inserted_count} scoring rubrics")
            
        except Exception as e:
            print(f"Error ingesting scoring rubrics: {str(e)}")
            db.rollback()
            raise
    
    def ingest_all(self, db: Session):
        print("Starting document ingestion process")
        
        try:
            self.ingest_job_descriptions()
            self.ingest_case_studies()
            self.ingest_scoring_rubrics(db)
            print("Document ingestion completed successfully")
        except Exception as e:
            print(f"Document ingestion failed: {str(e)}")
            raise
    
    def force_reingest_all(self, db: Session):
        print("Force reingesting all documents")
        
        self.document_hashes = {}
        self.save_document_hashes()
        
        self.qdrant_store.clear_collection("job_descriptions")
        self.qdrant_store.clear_collection("case_studies")
        
        self.ingest_all(db)