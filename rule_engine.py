import re


class RuleEngine:
    def __init__(self):
        self.buzzwords = ["blockchain", "nft", "metaverse", "web3"]
        self.impl_keywords = ["prototype", "implementation", "architecture", "stack", "code", "github", "repo", "demo"]
        self.revenue_keywords = ["revenue", "monetization", "business model", "subscription", "ads", "pricing", "sale"]
        self.scalability_keywords = ["scale", "scalability", "microservices", "kubernetes", "serverless", "sharding", "load", "distributed", "cloud"]

    def analyze(self, problem_text: str, solution_text: str):
        deductions = []
        total_penalty = 0.0

        text = (problem_text or "") + "\n" + (solution_text or "")
        lower = text.lower()

        # Implementation details check
        if not any(k in lower for k in self.impl_keywords):
            deductions.append("No implementation details provided — technical score reduced")
            total_penalty += 2.0

        # Hardware cost unrealistic check (simple heuristic)
        money_matches = re.findall(r"\$\s*([0-9,]+)|([0-9,]+)\s*k", text.lower())
        for m in money_matches:
            # m is tuple from the two capture groups
            val = None
            if m[0]:
                try:
                    val = int(m[0].replace(",", ""))
                except Exception:
                    val = None
            elif m[1]:
                try:
                    val = int(m[1]) * 1000
                except Exception:
                    val = None

            if val and val > 10000:
                deductions.append("Mentioned hardware cost > $10k — feasibility reduced")
                total_penalty += 2.0
                break

        # Revenue model check
        if not any(k in lower for k in self.revenue_keywords):
            deductions.append("No revenue model mentioned — sustainability reduced")
            total_penalty += 1.5

        # Buzzwords without justification
        for bw in self.buzzwords:
            if bw in lower:
                # simple justification presence check
                if "because" not in lower and "to" not in lower and "for" not in lower:
                    deductions.append(f"Uses buzzword '{bw}' without clear justification — innovation reduced")
                    total_penalty += 2.0

        # Scalability pathway check
        if not any(k in lower for k in self.scalability_keywords):
            deductions.append("Scalability pathway not described — scalability reduced")
            total_penalty += 2.0

        rule_score = max(0.0, 10.0 - total_penalty)

        return {
            "rule_score": round(rule_score, 2),
            "rule_deductions": deductions,
            "total_penalty": round(total_penalty, 2)
        }
