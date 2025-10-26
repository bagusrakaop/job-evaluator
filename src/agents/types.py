from pydantic import BaseModel, Field
from typing import List, Optional

class RubricEvaluation(BaseModel):
    """Single rubric evaluation result"""
    name: str = Field(description="Name of the rubric criterion")
    weight: float = Field(description="Weight of this criterion (0.0 to 1.0)")
    value: float = Field(description="Evaluated value for this criterion")

class CVExperience(BaseModel):
    title: str = Field(description="Job title")
    company: str = Field(description="Company name")
    duration: str = Field(description="Duration of employment")
    description: str = Field(description="Job description and responsibilities")

class CVProject(BaseModel):
    name: str = Field(description="Project name")
    description: str = Field(description="Project description")
    technologies: List[str] = Field(default_factory=list, description="Technologies used")

class CVData(BaseModel):
    name: str = Field(description="Full name of the candidate")
    contact_number: Optional[str] = Field(default=None, description="Contact phone number")
    email: str = Field(description="Email address")
    description: Optional[str] = Field(default=None, description="Professional summary or objective")
    skills: List[str] = Field(default_factory=list, description="List of skills")
    experience: List[CVExperience] = Field(default_factory=list, description="Work experience")
    achievements: List[str] = Field(default_factory=list, description="Notable achievements")
    projects: List[CVProject] = Field(default_factory=list, description="Personal or professional projects")

class ProjectData(BaseModel):
    title: str = Field(description="Project title")
    candidate_information: Optional[str] = Field(default=None, description="Candidate information")
    repository_link: Optional[str] = Field(default=None, description="Link to project repository")
    approach_design: str = Field(description="Description of the approach and design methodology")
    result_reflection: str = Field(description="Results achieved and reflections")