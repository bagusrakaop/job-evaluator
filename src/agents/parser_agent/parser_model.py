import dspy
from typing import List, Optional
from src.agents.types import CVExperience, CVProject

class CVStructuredModel(dspy.Signature):
    """You are a CV parser agent that extracts structured data from CV text.
    Parse a CV into structured data including name, contact, skills, experience, etc."""
    cv_text: str = dspy.InputField(desc="The raw text extracted from a CV")

    name: Optional[str] = dspy.OutputField(desc="Full name of the candidate (or None)")
    contact_number: Optional[str] = dspy.OutputField(desc="Contact phone number if available")
    email: Optional[str] = dspy.OutputField(desc="Email address if available")
    description: Optional[str] = dspy.OutputField(desc="Professional summary or objective (if available)")

    skills: List[str] = dspy.OutputField(desc="List of skills (empty list if none)")
    experience: List[CVExperience] = dspy.OutputField(desc="List of work experiences (empty list if none)")
    achievements: List[str] = dspy.OutputField(desc="Notable achievements (empty list if none)")
    projects: List[CVProject] = dspy.OutputField(desc="List of projects (empty list if none)")

class ProjectStructuredModel(dspy.Signature):
    """You are a project parser agent that extracts structured data from project report text.
    Parse a project report into structured data including title, candidate info, repository link, etc."""
    project_text: str = dspy.InputField(desc="The raw text extracted from a project report")

    title: Optional[str] = dspy.OutputField(desc="Project title (or None)")
    candidate_information: Optional[str] = dspy.OutputField(desc="Candidate information (if available)")
    repository_link: Optional[str] = dspy.OutputField(desc="Link to project repository (if available)")
    approach_design: Optional[str] = dspy.OutputField(desc="Description of the approach and design methodology")
    result_reflection: Optional[str] = dspy.OutputField(desc="Results achieved and reflections")