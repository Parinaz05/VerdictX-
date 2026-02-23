import re


class BiasChecker:
    def __init__(self):
        self.hype_words = ["ai", "deep learning", "gpt", "web3", "blockchain", "nft", "metaverse"]
        self.surveillance_terms = ["camera", "surveillance", "face recognition", "biometric", "tracking", "location", "gps"]
        self.disc_terms = ["race", "gender", "religion", "ethnic", "sexual orientation", "discrim"]

    def analyze(self, text: str):
        flags = []
        penalty = 0.0
        lower = (text or "").lower()

        # Hype over-reliance
        hype_count = sum(1 for w in self.hype_words if w in lower)
        if hype_count >= 2:
            flags.append("Over-reliance on hype technologies detected")
            penalty += 3.0

        # Surveillance/privacy risk
        surv_count = sum(1 for w in self.surveillance_terms if w in lower)
        if surv_count >= 1 and "consent" not in lower and "privacy" not in lower:
            flags.append("Potential surveillance/privacy risk (consent/privacy not addressed)")
            penalty += 3.0

        # Discriminatory or harmful logic
        disc_count = sum(1 for w in self.disc_terms if w in lower)
        if disc_count >= 1:
            flags.append("Potential discriminatory or harmful logic detected")
            penalty += 3.0

        ethics_score = max(0.0, 10.0 - penalty)

        return {
            "ethics_score": round(ethics_score, 2),
            "ethical_flags": flags,
            "penalty": round(penalty, 2)
        }
