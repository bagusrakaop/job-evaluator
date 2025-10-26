import json
from celery import current_task
from sqlalchemy import select
from sqlalchemy.orm import Session
from src.celery_app import app
from src.database import SessionLocal
from src.cv.models import Document, Evaluation, ScoringRubric
from src.cv.utils import extract_text_from_pdf
from src.agents.parser_agent.parser_agent import CVParserAgent, ProjectParserAgent
from src.agents.query_agent.query_agent import JobDescriptionQueryAgent, CaseStudyQueryAgent
from src.agents.evaluator_agent.eval_agent import CVEvaluatorAgent, ProjectEvaluatorAgent, SummaryAgent
from src.agents.base_agent import configure_dspy

@app.task(bind=True, autoretry_for=(Exception,), retry_kwargs={'max_retries': 3, 'countdown': 5})
def evaluate_candidate(self, job_title: str, cv_id: str, project_report_id: str):
    db: Session = SessionLocal()
    evaluation = None
    
    try:
        task_id = str(self.request.id)
        current_task.update_state(
            state='PROGRESS',
            meta={'current': 0, 'total': 100, 'status': 'Starting evaluation'}
        )
        
        cv_doc = db.execute(
            select(Document).where(Document.id == cv_id)
        ).scalar_one_or_none()
        
        project_doc = db.execute(
            select(Document).where(Document.id == project_report_id)
        ).scalar_one_or_none()
        
        if not cv_doc or not project_doc:
            raise ValueError("One or both documents not found")
        
        evaluation = db.execute(
            select(Evaluation).where(Evaluation.id == task_id)
        ).scalar_one_or_none()
        
        if not evaluation:
            evaluation = Evaluation(
                id=task_id,
                job_title=job_title,
                cv_id=cv_id,
                project_report_id=project_report_id,
                status="processing"
            )
            db.add(evaluation)
        else:
            evaluation.status = "processing"
            evaluation.job_title = job_title
            evaluation.cv_id = cv_id
            evaluation.project_report_id = project_report_id
        
        db.commit()
        
        current_task.update_state(
            state='PROGRESS',
            meta={'current': 10, 'total': 100, 'status': 'Loading scoring rubrics'}
        )
        
        cv_rubrics = db.execute(
            select(ScoringRubric).where(ScoringRubric.type == "CV")
        ).scalars().all()
        
        project_rubrics = db.execute(
            select(ScoringRubric).where(ScoringRubric.type == "Project Report")
        ).scalars().all()
        
        cv_rubrics_data = [
            {
                "name": rubric.name,
                "weight": rubric.weight,
                "description": rubric.description,
                "min_value": rubric.min_value,
                "max_value": rubric.max_value,
                "final_rubric": {
                    "final_min_range": rubric.final_rubric.final_min_range,
                    "final_max_range": rubric.final_rubric.final_max_range
                } if rubric.final_rubric else None
            }
            for rubric in cv_rubrics
        ]
        
        project_rubrics_data = [
            {
                "name": rubric.name,
                "weight": rubric.weight,
                "description": rubric.description,
                "min_value": rubric.min_value,
                "max_value": rubric.max_value,
                "final_rubric": {
                    "final_min_range": rubric.final_rubric.final_min_range,
                    "final_max_range": rubric.final_rubric.final_max_range
                } if rubric.final_rubric else None
            }
            for rubric in project_rubrics
        ]
        
        if not cv_rubrics_data or not project_rubrics_data:
            raise ValueError("Scoring rubrics not found. Please ingest rubrics first.")
        
        current_task.update_state(
            state='PROGRESS',
            meta={'current': 20, 'total': 100, 'status': 'Processing CV'}
        )
        
        configure_dspy()
        
        cv_text = extract_text_from_pdf(cv_doc.file_path)
        
        if not cv_text.strip():
            raise ValueError("No text extracted from CV document")
        
        cv_parser = CVParserAgent()
        cv_data = cv_parser(cv_text)
        
        if "error" in cv_data:
            raise ValueError(f"Failed to parse CV: {cv_data['error']}")
        
        current_task.update_state(
            state='PROGRESS',
            meta={'current': 35, 'total': 100, 'status': 'Querying job descriptions'}
        )
        
        job_query_agent = JobDescriptionQueryAgent(job_title)
        job_context_list = job_query_agent(cv_data)
        
        job_context = json.dumps(job_context_list) if isinstance(job_context_list, list) else str(job_context_list)
        
        current_task.update_state(
            state='PROGRESS',
            meta={'current': 45, 'total': 100, 'status': 'Evaluating CV'}
        )
        
        cv_evaluator = CVEvaluatorAgent()
        cv_result = cv_evaluator(cv_data, job_context, cv_rubrics_data)
        
        if "error" in cv_result:
            raise ValueError(f"Failed to evaluate CV: {cv_result['error']}")
        
        current_task.update_state(
            state='PROGRESS',
            meta={'current': 50, 'total': 100, 'status': 'Processing Project Report'}
        )
        
        project_text = extract_text_from_pdf(project_doc.file_path)
        
        if not project_text.strip():
            raise ValueError("No text extracted from project report document")
        
        project_parser = ProjectParserAgent()
        project_data = project_parser(project_text)
        
        if "error" in project_data:
            raise ValueError(f"Failed to parse project report: {project_data['error']}")
        
        current_task.update_state(
            state='PROGRESS',
            meta={'current': 65, 'total': 100, 'status': 'Querying case studies'}
        )
        
        case_query_agent = CaseStudyQueryAgent(job_title)
        case_context_list = case_query_agent(project_data)
        
        case_context = json.dumps(case_context_list) if isinstance(case_context_list, list) else str(case_context_list)
        
        current_task.update_state(
            state='PROGRESS',
            meta={'current': 75, 'total': 100, 'status': 'Evaluating project'}
        )
        
        project_evaluator = ProjectEvaluatorAgent()
        project_result = project_evaluator(project_data, case_context, project_rubrics_data)
        
        if "error" in project_result:
            raise ValueError(f"Failed to evaluate project: {project_result['error']}")
        
        current_task.update_state(
            state='PROGRESS',
            meta={'current': 85, 'total': 100, 'status': 'Generating summary'}
        )
        
        summary_agent = SummaryAgent()
        overall_summary = summary_agent(
            cv_result["feedback"],
            cv_result["match_rate"],
            project_result["feedback"],
            project_result["score"]
        )
        
        current_task.update_state(
            state='PROGRESS',
            meta={'current': 95, 'total': 100, 'status': 'Saving results'}
        )
        
        evaluation.cv_match_rate = cv_result["match_rate"]
        evaluation.cv_feedback = cv_result["feedback"]
        evaluation.cv_rubric_results = cv_result["rubric_results"]
        evaluation.project_score = project_result["score"]
        evaluation.project_feedback = project_result["feedback"]
        evaluation.project_rubric_results = project_result["rubric_results"]
        evaluation.overall_summary = overall_summary
        evaluation.status = "completed"
        
        db.commit()
        
        return {
            "id": task_id,
            "status": "completed",
            "result": {
                "cv_match_rate": cv_result["match_rate"],
                "cv_feedback": cv_result["feedback"],
                "project_score": project_result["score"],
                "project_feedback": project_result["feedback"],
                "overall_summary": overall_summary
            }
        }
    
    except Exception as e:
        if evaluation:
            evaluation.status = "failed"
            db.commit()
        
        print(f"Error in evaluate_candidate task: {str(e)}")
        raise

    finally:
        db.close()