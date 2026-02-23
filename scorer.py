import requests
import json
import re
from typing import List


class ProjectScorer:

    def __init__(self, model="mistral", max_tokens=250):
        self.model = model
        self.max_tokens = max_tokens
        self.judges = [
            ("Technical Judge", "Evaluate technical correctness, implementation feasibility and technical depth."),
            ("Social Impact Judge", "Evaluate societal impact, accessibility, and ethical considerations."),
            ("Business Feasibility Judge", "Evaluate market fit, revenue model, sustainability and feasibility at scale.")
        ]

    # -----------------------------
    # OLLAMA QUERY
    # -----------------------------

    def _query_ollama(self, prompt: str):
        try:
            resp = requests.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "num_predict": self.max_tokens,
                        "temperature": 0.2
                    }
                },
                timeout=60
            )

            resp.raise_for_status()
            data = resp.json()

            # Ollama returns {"response": "..."}
            return data.get("response", "")

        except requests.exceptions.RequestException as e:
            print("OLLAMA ERROR:", e)
            return f"__ERROR__:{str(e)}"

    # -----------------------------
    # ROBUST JSON PARSER
    # -----------------------------

    def _extract_json(self, raw: str):

        if not raw:
            return None

        # Try direct parse
        try:
            return json.loads(raw)
        except:
            pass

        # Extract JSON block
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except:
                return None

        return None

    # -----------------------------
    # MULTI JUDGE SCORING
    # -----------------------------

    def score_project_multi_judge(self, problem: str, solution: str, similarity_penalty: float = 0.0):

        combined = f"Problem:\n{problem}\n\nSolution:\n{solution}\n"
        judge_results = []

        for name, role_desc in self.judges:

            prompt = f"""
You are {name}. {role_desc}

Evaluate on 0-10 numeric scale:

- relevance
- feasibility
- innovation
- impact
- scalability
- technical_depth

IMPORTANT:
Return ONLY valid JSON.
No explanation.
No markdown.
No extra text.

Format:

{{
    "relevance_score": number,
    "feasibility_score": number,
    "innovation_score": number,
    "impact_score": number,
    "scalability_score": number,
    "technical_depth_score": number,
    "strengths": "...",
    "weaknesses": "...",
    "improvements": "..."
}}

{combined}
"""

            raw = self._query_ollama(prompt)

            print("\n------ RAW LLM OUTPUT ------")
            print(raw)

            parsed = self._extract_json(raw)

            # If JSON parsing fails
            if not parsed or "__ERROR__" in raw:
                parsed = {
                    "relevance_score": 5,
                    "feasibility_score": 5,
                    "innovation_score": 5,
                    "impact_score": 5,
                    "scalability_score": 5,
                    "technical_depth_score": 5,
                    "strengths": "Fallback used due to LLM issue.",
                    "weaknesses": "",
                    "improvements": ""
                }

            judge_results.append({
                "judge": name,
                "result": parsed
            })

        # -----------------------------
        # AGGREGATION
        # -----------------------------

        agg = {
            "relevance_score": 0.0,
            "feasibility_score": 0.0,
            "innovation_score": 0.0,
            "impact_score": 0.0,
            "scalability_score": 0.0,
            "technical_depth_score": 0.0,
            "strengths": [],
            "weaknesses": [],
            "improvements": []
        }

        for jr in judge_results:
            r = jr["result"]

            for key in agg:
                if key.endswith("_score"):
                    agg[key] += float(r.get(key, 0))

            if r.get("strengths"):
                agg["strengths"].append(r["strengths"])

            if r.get("weaknesses"):
                agg["weaknesses"].append(r["weaknesses"])

            if r.get("improvements"):
                agg["improvements"].append(r["improvements"])

        n = len(judge_results)

        averaged = {
            k: round(v / n, 2)
            for k, v in agg.items()
            if k.endswith("_score")
        }

        # -----------------------------
        # WEIGHTED FINAL
        # -----------------------------

        uniqueness = averaged.get("innovation_score", 0) * (1 - similarity_penalty)

        llm_overall = (
            averaged.get("relevance_score", 0) * 0.2 +
            averaged.get("feasibility_score", 0) * 0.2 +
            uniqueness * 0.2 +
            averaged.get("impact_score", 0) * 0.2 +
            averaged.get("scalability_score", 0) * 0.1 +
            averaged.get("technical_depth_score", 0) * 0.1
        )

        return {
            "judge_results": judge_results,
            "averaged_scores": averaged,
            "llm_overall": round(llm_overall, 2),
            "aggregated_strengths": "\n---\n".join(agg["strengths"]),
            "aggregated_weaknesses": "\n---\n".join(agg["weaknesses"]),
            "aggregated_improvements": "\n---\n".join(agg["improvements"])
        }
