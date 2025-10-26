import dspy
from typing import Dict, Any, List
from src.agents.query_agent.query_tool import QdrantSearchTool
from src.agents.query_agent.query_model import JobDescriptionQuery, CaseStudyQuery
from src.cv.utils import retry_on_error

class JobDescriptionQueryAgent(dspy.Module):
    def __init__(self, job_title):
        super().__init__()
        self.job_title = job_title
        self.tool = QdrantSearchTool()
        self.react = dspy.ReAct(
            signature=JobDescriptionQuery,
            tools=[self.tool.search_job_descriptions],
            max_iters=3
        )
    
    @retry_on_error(max_retries=3, delay=1)
    def forward(self, cv_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        try:
            prediction = self.react(cv_data=cv_data)
            return prediction.query_context
        except Exception as e:
            print(f"Warning: ReAct query failed: {e}")
            return self._fallback_search(cv_data)
    
    def _fallback_search(self, cv_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        skills = cv_data.get("skills", [])
        experience = cv_data.get("experience", [])
        
        search_query_parts = []
        
        if skills and isinstance(skills, list):
            search_query_parts.extend(skills[:5])  
        
        if experience and isinstance(experience, list):
            for exp in experience[:2]: 
                if isinstance(exp, dict):
                    title = exp.get("title", "")
                    if title:
                        search_query_parts.append(title)
        
        search_query = " ".join(search_query_parts) if search_query_parts else self.job_title
        results = self.tool.search_job_descriptions(search_query, limit=3)
        
        if isinstance(results, str):
            return [{"text": results}]
        elif isinstance(results, list):
            return results
        elif isinstance(results, dict):
            return [results]
        return []
    
class CaseStudyQueryAgent(dspy.Module):
    def __init__(self, job_title):
        super().__init__()
        self.job_title = job_title
        self.tool = QdrantSearchTool()
        self.react = dspy.ReAct(
            signature=CaseStudyQuery,
            tools=[self.tool.search_case_studies],
            max_iters=3
        )
    
    @retry_on_error(max_retries=3, delay=1)
    def forward(self, project_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        try:
            prediction = self.react(project_data=project_data)
            return prediction.query_context
        except Exception as e:
            print(f"Warning: ReAct query failed: {e}")
            return self._fallback_search(project_data)
    
    def _fallback_search(self, project_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        title = project_data.get("title", "")
        approach_design = project_data.get("approach_design", "")
        
        search_query_parts = []
        
        if title:
            search_query_parts.append(title)
        
        if approach_design:
            search_query_parts.append(approach_design[:200])
        
        search_query = " ".join(search_query_parts) if search_query_parts else self.job_title
        results = self.tool.search_case_studies(search_query, limit=3)
        
        if isinstance(results, str):
            return [{"text": results}]
        elif isinstance(results, list):
            return results
        elif isinstance(results, dict):
            return [results]
        return []