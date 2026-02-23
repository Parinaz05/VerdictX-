from datetime import datetime
from embedding_services import EmbeddingService
from scorer import ProjectScorer
from database import HackathonDatabase
from similarity_engine import compute_novelty
from rule_engine import RuleEngine
from bias_checker import BiasChecker
import numpy as np


class EvaluationPipeline:
    def __init__(self, db: HackathonDatabase = None, embedder: EmbeddingService = None, scorer: ProjectScorer = None):
        self.db = db or HackathonDatabase()
        self.embedder = embedder or EmbeddingService()
        self.scorer = scorer or ProjectScorer()
        self.rule_engine = RuleEngine()
        self.bias_checker = BiasChecker()

    def evaluate_and_persist(self, project_name: str, team_name: str, problem: str, solution: str):
        combined = (problem or "") + "\n" + (solution or "")

        # Embedding
        new_emb = self.embedder.generate_embedding(combined)

        # Novelty
        novelty_info = compute_novelty(new_emb, self.embedder.dataset_embeddings)

        similarity_score = novelty_info.get("similarity_score", 0.0)
        most_similar = novelty_info.get("most_similar_project")
        novelty_score = novelty_info.get("novelty_score", 1.0)

        # Rule engine
        rules = self.rule_engine.analyze(problem, solution)

        # Bias / ethics check
        ethics = self.bias_checker.analyze(combined)

        # LLM multi-judge scoring (guard against LLM/network failures)
        try:
            scorer_res = self.scorer.score_project_multi_judge(problem, solution, similarity_penalty=similarity_score)
            llm_overall = scorer_res.get("llm_overall", 0.0)
        except Exception as e:
            # Fallback: zeroed LLM scores and include error note
            scorer_res = {
                "judge_results": [],
                "averaged_scores": {
                    "relevance_score": 0,
                    "feasibility_score": 0,
                    "innovation_score": 0,
                    "impact_score": 0,
                    "scalability_score": 0,
                    "technical_depth_score": 0
                },
                "aggregated_strengths": "",
                "aggregated_weaknesses": "",
                "aggregated_improvements": "",
                "llm_overall": 0.0,
                "llm_error": str(e)
            }
            llm_overall = 0.0

        # Hybrid final score: scale novelty to 0-10
        novelty_scaled = novelty_score * 10.0

        final_score = (
            llm_overall * 0.6 +
            rules.get("rule_score", 0.0) * 0.2 +
            novelty_scaled * 0.1 +
            ethics.get("ethics_score", 0.0) * 0.1
        )

        final_score = round(final_score, 2)

        # Detect LLM errors returned as raw markers and surface them
        llm_error_msg = None
        for jr in scorer_res.get("judge_results", []):
            raw = jr.get("result", {}).get("raw_output") or ""
            if isinstance(raw, str) and raw.startswith("__ERROR__"):
                llm_error_msg = raw
                break

        # Build output structure
        averaged = scorer_res.get("averaged_scores", {})

        output = {
            "scores": {
                "relevance": averaged.get("relevance_score", 0),
                "technical": averaged.get("technical_depth_score", 0),
                "feasibility": averaged.get("feasibility_score", 0),
                "innovation": averaged.get("innovation_score", 0),
                "impact": averaged.get("impact_score", 0),
                "scalability": averaged.get("scalability_score", 0),
                "ethics": ethics.get("ethics_score", 0),
                "novelty": novelty_score
            },
            "final_score": final_score,
            "similar_to": most_similar,
            "similarity_score": similarity_score,
            "rule_deductions": rules.get("rule_deductions", []),
            "ethical_flags": ethics.get("ethical_flags", []),
            "llm_reasoning": {
                "judge_results": scorer_res.get("judge_results", []),
                "aggregated_strengths": scorer_res.get("aggregated_strengths", ""),
                "aggregated_weaknesses": scorer_res.get("aggregated_weaknesses", ""),
                "aggregated_improvements": scorer_res.get("aggregated_improvements", "")
            },
            "improvement_plan": self._build_improvement_plan(rules.get("rule_deductions", []), ethics.get("ethical_flags", []))
        }

        if llm_error_msg:
            output["llm_error"] = llm_error_msg

        # Persist: project, embedding, and scores
        submission_date = datetime.now().strftime("%Y-%m-%d")
        project_id = self.db.add_project(project_name, team_name, problem, solution, submission_date)
        self.db.save_embedding(project_id, np.array(new_emb))

        # Prepare scores for DB (backwards-compatible keys)
        db_scores = {
            "relevance_score": averaged.get("relevance_score", 0),
            "feasibility_score": averaged.get("feasibility_score", 0),
            "innovation_score": averaged.get("innovation_score", 0),
            "impact_score": averaged.get("impact_score", 0),
            "scalability_score": averaged.get("scalability_score", 0),
            "technical_depth_score": averaged.get("technical_depth_score", 0),
            "uniqueness_score": round(novelty_scaled, 2),
            "overall_score": final_score,
            "strengths": scorer_res.get("aggregated_strengths", ""),
            "weaknesses": scorer_res.get("aggregated_weaknesses", ""),
            "improvements": scorer_res.get("aggregated_improvements", "")
        }

        self.db.save_scores(project_id, db_scores, most_similar, similarity_score)

        return output

    def _build_improvement_plan(self, rule_deductions, ethical_flags):
        plan = []
        # Prioritize rule deductions
        for d in rule_deductions[:3]:
            if len(plan) < 3:
                if "revenue" in d.lower():
                    plan.append("Clarify revenue model")
                elif "scalability" in d.lower():
                    plan.append("Define scaling infrastructure and pathway")
                elif "implementation" in d.lower():
                    plan.append("Provide concrete implementation details and prototype")
                else:
                    plan.append(d)

        # Fill remaining with ethics-related or generic items
        if len(plan) < 3 and ethical_flags:
            plan.append("Address ethical concerns: " + ethical_flags[0])

        while len(plan) < 3:
            plan.append("Provide implementation timeline")

        return plan
