import dspy
import json
from src.agents.evaluator_agent.eval_model import CVEvaluation, ProjectEvaluation, OverallSummary
from src.cv.utils import retry_on_error

class CVEvaluatorAgent(dspy.Module):
    def __init__(self):
        super().__init__()
        self.generate = dspy.ChainOfThought(CVEvaluation)
    
    @retry_on_error(max_retries=3, delay=1)
    def forward(self, cv_data, job_context, scoring_rubric):
        prediction = self.generate(
            cv_data=cv_data,
            job_context=job_context,
            scoring_rubric=scoring_rubric
        )
        
        try:
            if isinstance(prediction.rubric_results, list):
                rubric_results = prediction.rubric_results
                rubric_results = [
                    r.model_dump() if hasattr(r, 'model_dump') else r 
                    for r in rubric_results
                ]
            elif isinstance(prediction.rubric_results, str):
                rubric_results = json.loads(prediction.rubric_results)
            else:
                rubric_results = []
            
            match_rate = 0.0
            for rubric in rubric_results:
                if isinstance(rubric, dict) and "weight" in rubric and "value" in rubric:
                    weight = rubric.get("weight", 0)
                    value = rubric.get("value", 0)

                    for rubric_def in scoring_rubric:
                        if rubric_def.get("name") == rubric.get("name"):
                            try:
                                min_val = float(rubric_def.get("min_value", 0))
                                max_val = float(rubric_def.get("max_value", 5))

                                final_min = rubric_def.get("final_min_range")
                                final_max = rubric_def.get("final_max_range")
                                if final_min is None or final_max is None:
                                    final_r = rubric_def.get("final_rubric")
                                    if isinstance(final_r, dict):
                                        final_min = final_r.get("final_min_range")
                                        final_max = final_r.get("final_max_range")

                                if final_min is None or final_max is None:
                                    final_min, final_max = 0.0, 1.0

                                final_min = float(final_min)
                                final_max = float(final_max)

                                denom = (max_val - min_val) if (max_val - min_val) != 0 else 1.0
                                ratio = (float(value) - min_val) / denom
                            
                                ratio = max(0.0, min(1.0, ratio))

                                mapped = final_min + ratio * (final_max - final_min)

                                final_den = (final_max - final_min) if (final_max - final_min) != 0 else 1.0
                                normalized_final = (mapped - final_min) / final_den

                                match_rate += weight * normalized_final
                            except Exception:
                                pass
                            break

            match_rate = max(0.0, min(1.0, match_rate))
            
            return {
                "feedback": prediction.feedback,
                "rubric_results": rubric_results,
                "match_rate": match_rate
            }
        except (json.JSONDecodeError, KeyError, TypeError, ZeroDivisionError) as e:
            return {
                "error": f"Failed to calculate CV match rate: {str(e)}",
                "feedback": prediction.feedback,
                "rubric_results": prediction.rubric_results,
                "match_rate": 0.0
            }

class ProjectEvaluatorAgent(dspy.Module):
    def __init__(self):
        super().__init__()
        self.generate = dspy.ChainOfThought(ProjectEvaluation)
    
    @retry_on_error(max_retries=3, delay=1)
    def forward(self, project_data, case_context, scoring_rubric):
        prediction = self.generate(
            project_data=project_data,
            case_context=case_context,
            scoring_rubric=scoring_rubric
        )
        
        try:
            if isinstance(prediction.rubric_results, list):
                rubric_results = prediction.rubric_results
                rubric_results = [
                    r.model_dump() if hasattr(r, 'model_dump') else r 
                    for r in rubric_results
                ]
            elif isinstance(prediction.rubric_results, str):
                rubric_results = json.loads(prediction.rubric_results)
            else:
                rubric_results = []
            
            score = 0.0
            for rubric in rubric_results:
                if isinstance(rubric, dict) and "weight" in rubric and "value" in rubric:
                    weight = rubric.get("weight", 0)
                    value = rubric.get("value", 0)

                    for rubric_def in scoring_rubric:
                        if rubric_def.get("name") == rubric.get("name"):
                            try:
                                min_val = float(rubric_def.get("min_value", 0))
                                max_val = float(rubric_def.get("max_value", 5))

                                final_min = rubric_def.get("final_min_range")
                                final_max = rubric_def.get("final_max_range")
                                if final_min is None or final_max is None:
                                    final_r = rubric_def.get("final_rubric")
                                    if isinstance(final_r, dict):
                                        final_min = final_r.get("final_min_range")
                                        final_max = final_r.get("final_max_range")

                                if final_min is None or final_max is None:
                                    final_min, final_max = 0.0, 5.0

                                final_min = float(final_min)
                                final_max = float(final_max)

                                denom = (max_val - min_val) if (max_val - min_val) != 0 else 1.0
                                ratio = (float(value) - min_val) / denom
                                ratio = max(0.0, min(1.0, ratio))

                                mapped = final_min + ratio * (final_max - final_min)
                                score += weight * mapped
                            except Exception:
                                pass
                            break

            try:
                global_min = min([float(r.get("final_min_range")) for r in scoring_rubric if r.get("final_min_range") is not None], default=0.0)
                global_max = max([float(r.get("final_max_range")) for r in scoring_rubric if r.get("final_max_range") is not None], default=5.0)
            except Exception:
                global_min, global_max = 0.0, 5.0

            score = max(global_min, min(global_max, score))
            
            return {
                "feedback": prediction.feedback,
                "rubric_results": rubric_results,
                "score": score
            }
        except (json.JSONDecodeError, KeyError, TypeError, ZeroDivisionError) as e:
            return {
                "error": f"Failed to calculate project score: {str(e)}",
                "feedback": prediction.feedback,
                "rubric_results": prediction.rubric_results,
                "score": 0.0
            }

class SummaryAgent(dspy.Module):
    def __init__(self):
        super().__init__()
        self.generate = dspy.ChainOfThought(OverallSummary)
    
    @retry_on_error(max_retries=3, delay=1)
    def forward(self, cv_feedback, cv_match_rate, project_feedback, project_score):
        prediction = self.generate(
            cv_feedback=cv_feedback,
            cv_match_rate=cv_match_rate,
            project_feedback=project_feedback,
            project_score=project_score
        )
        return prediction.summary