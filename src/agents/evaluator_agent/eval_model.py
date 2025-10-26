import dspy
from typing import List, Dict, Any
from src.agents.types import RubricEvaluation

class CVEvaluation(dspy.Signature):
    """You are a CV evaluator agent that evaluate CVs concisely.
    Evaluate a CV against job descriptions and scoring rubrics."""
    cv_data: Dict[str, Any] = dspy.InputField(desc="Structured data from a CV (dict)")
    job_context: str = dspy.InputField(desc="Relevant context from job descriptions (text)")
    scoring_rubric: List[Dict[str, Any]] = dspy.InputField(desc="Scoring rubric definitions (list of dicts)")

    feedback: str = dspy.OutputField(desc="Detailed feedback on the CV against the job descriptions. Give only 3-5 sentences without any numbering or bullet points, just pure sentences.")
    rubric_results: List[RubricEvaluation] = dspy.OutputField(desc="List of rubric evaluation results")

class ProjectEvaluation(dspy.Signature):
    """You are a project evaluator agent that evaluate project reports concisely.
    Evaluate a project report against case study brief and scoring rubrics."""
    project_data: Dict[str, Any] = dspy.InputField(desc="Structured data from a project report (dict)")
    case_context: str = dspy.InputField(desc="Relevant context from case study brief (text)")
    scoring_rubric: List[Dict[str, Any]] = dspy.InputField(desc="Scoring rubric definitions (list of dicts)")

    feedback: str = dspy.OutputField(desc="Detailed feedback on the project against the case study brief. Give only 3-5 sentences without any numbering or bullet points, just pure sentences.")
    rubric_results: List[RubricEvaluation] = dspy.OutputField(desc="List of rubric evaluation results")

class OverallSummary(dspy.Signature):
    """You are an overall evaluator agent that summarizes candidate evaluation.
    Generate an overall summary of the candidate's evaluation."""
    cv_feedback: str = dspy.InputField(desc="Feedback from CV evaluation")
    cv_match_rate: float = dspy.InputField(desc="CV match rate as a decimal (0.0 to 1.0)")
    project_feedback: str = dspy.InputField(desc="Feedback from project evaluation")
    project_score: float = dspy.InputField(desc="Project score (final range depends on final scoring rubric)")
    
    summary: str = dspy.OutputField(desc="Overall summary of the candidate's evaluation, including strengths, weaknesses, and hiring recommendation. Keep it concise within 3-5 sentences.")