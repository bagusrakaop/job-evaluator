import dspy
from typing import Dict, Any
from src.agents.parser_agent.parser_model import (
    CVStructuredModel,
    ProjectStructuredModel
)
from src.cv.utils import retry_on_error
from src.agents.types import (
    CVExperience,
    CVProject,
    CVData,
    ProjectData
)

class CVParserAgent(dspy.Module):
    def __init__(self):
        super().__init__()
        self.generate = dspy.ChainOfThought(CVStructuredModel)
    
    @retry_on_error(max_retries=3, delay=1)
    def forward(self, cv_text: str) -> Dict[str, Any]:
        try:
            prediction = self.generate(cv_text=cv_text)
            
            experience = []
            try:
                if hasattr(prediction, 'experience') and prediction.experience:
                    if isinstance(prediction.experience, list):
                        for exp in prediction.experience:
                            if isinstance(exp, dict):
                                experience.append(CVExperience(
                                    title=exp.get("title", ""),
                                    company=exp.get("company", ""),
                                    duration=exp.get("duration", ""),
                                    description=exp.get("description", "")
                                ).model_dump())
                            elif hasattr(exp, 'model_dump'):
                                experience.append(exp.model_dump())
            except (TypeError, ValueError, AttributeError) as e:
                print(f"Warning: Failed to parse experience: {e}")
                experience = []
            
            projects = []
            try:
                if hasattr(prediction, 'projects') and prediction.projects:
                    if isinstance(prediction.projects, list):
                        for proj in prediction.projects:
                            if isinstance(proj, dict):
                                projects.append(CVProject(
                                    name=proj.get("name", ""),
                                    description=proj.get("description", ""),
                                    technologies=proj.get("technologies", []) if isinstance(proj.get("technologies"), list) else []
                                ).model_dump())
                            elif hasattr(proj, 'model_dump'):
                                projects.append(proj.model_dump())
            except (TypeError, ValueError, AttributeError) as e:
                print(f"Warning: Failed to parse projects: {e}")
                projects = []
            
            skills = []
            if hasattr(prediction, 'skills') and prediction.skills:
                if isinstance(prediction.skills, list):
                    skills = [str(s) for s in prediction.skills if s]
                else:
                    skills = []
            
            achievements = []
            if hasattr(prediction, 'achievements') and prediction.achievements:
                if isinstance(prediction.achievements, list):
                    achievements = [str(a) for a in prediction.achievements if a]
                else:
                    achievements = []
            
            contact_number = None
            if hasattr(prediction, 'contact_number') and prediction.contact_number and str(prediction.contact_number).strip() not in ['N/A', 'null', 'None', '']:
                contact_number = str(prediction.contact_number)
            
            description = None
            if hasattr(prediction, 'description') and prediction.description and str(prediction.description).strip() not in ['N/A', 'null', 'None', '']:
                description = str(prediction.description)
            
            name = "Unknown"
            if hasattr(prediction, 'name') and prediction.name:
                name = str(prediction.name).strip() or "Unknown"
            
            email = ""
            if hasattr(prediction, 'email') and prediction.email:
                email = str(prediction.email).strip()
            
            cv_data = CVData(
                name=name,
                contact_number=contact_number,
                email=email,
                description=description,
                skills=skills,
                experience=experience,
                achievements=achievements,
                projects=projects
            )
            
            return cv_data.model_dump()
            
        except Exception as e:
            print(f"Error in CVParserAgent: {e}")
            return CVData(
                name="Unknown",
                email="",
                skills=[],
                experience=[],
                achievements=[],
                projects=[]
            ).model_dump()


class ProjectParserAgent(dspy.Module):
    def __init__(self):
        super().__init__()
        self.generate = dspy.ChainOfThought(ProjectStructuredModel)
    
    @retry_on_error(max_retries=3, delay=1)
    def forward(self, project_text: str) -> Dict[str, Any]:
        try:
            prediction = self.generate(project_text=project_text)
            
            candidate_information = None
            if hasattr(prediction, 'candidate_information') and prediction.candidate_information:
                val = str(prediction.candidate_information).strip()
                if val not in ['N/A', 'null', 'None', '']:
                    candidate_information = val
            
            repository_link = None
            if hasattr(prediction, 'repository_link') and prediction.repository_link:
                val = str(prediction.repository_link).strip()
                if val not in ['N/A', 'null', 'None', '']:
                    repository_link = val
            
            title = "Untitled Project"
            if hasattr(prediction, 'title') and prediction.title:
                title = str(prediction.title).strip() or "Untitled Project"
            
            approach_design = ""
            if hasattr(prediction, 'approach_design') and prediction.approach_design:
                approach_design = str(prediction.approach_design).strip()
            
            result_reflection = ""
            if hasattr(prediction, 'result_reflection') and prediction.result_reflection:
                result_reflection = str(prediction.result_reflection).strip()
            
            project_data = ProjectData(
                title=title,
                candidate_information=candidate_information,
                repository_link=repository_link,
                approach_design=approach_design,
                result_reflection=result_reflection
            )
            
            return project_data.model_dump()
            
        except Exception as e:
            print(f"Error in ProjectParserAgent: {e}")
            return ProjectData(
                title="Untitled Project",
                approach_design="",
                result_reflection=""
            ).model_dump()