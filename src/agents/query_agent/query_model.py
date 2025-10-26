import dspy
from typing import Dict, Any, List

class JobDescriptionQuery(dspy.Signature):
    """You are a job description query agent that retrieves the closest job description context based on CV data.
    Given structured CV data, query the job-description vector-store to retrieve closest job-description context."""
    cv_data: Dict[str, Any] = dspy.InputField(desc="Structured data from a CV (dict)")

    query_context: List[Dict[str, Any]] = dspy.OutputField(desc="List of relevant job description contexts (list of dicts)")

class CaseStudyQuery(dspy.Signature):
    """You are a case study query agent that retrieves the closest case study brief context based on project report data.
    Given structured project data, query the case-study brief vector-store to retrieve relevant brief context."""
    project_data: Dict[str, Any] = dspy.InputField(desc="Structured data from a project report (dict)")
    
    query_context: List[Dict[str, Any]] = dspy.OutputField(desc="List of relevant case study contexts (list of dicts)")