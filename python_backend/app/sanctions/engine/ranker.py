from typing import Dict, Any, List


# Severity weights by sanctions program
PROGRAM_RISK_WEIGHTS: Dict[str, float] = {
    "OFAC-SDN": 1.0,
    "RUSSIA-EO14024": 0.95,
    "IRAN-EO13846": 0.95,
    "NORTH-KOREA": 1.0,
    "TERRORISM-SDGT": 1.0,
    "BIS-ENTITY": 0.90,
    "EU-CONSOLIDATED": 0.85,
    "UN-SANCTIONS": 0.90,
    "UK-HMT": 0.85,
    "MHA-DGFT": 0.80,
    "SECTORAL": 0.70,
}


class LearnToRankCaseAssister:
    """
    Learn-to-Rank Case Prioritization Engine (E4-S3).
    Ranks compliance review queue by likely true-match materiality based on match score,
    program severity, and tenant historical disposition patterns.
    """

    @staticmethod
    def calculate_priority(
        match_score: float,
        programs: List[str],
        historical_true_hit_rate: float = 0.50,
        is_sla_near_breach: bool = False
    ) -> Dict[str, Any]:
        # Determine highest program risk
        program_risk = 0.50
        if programs:
            program_risk = max((PROGRAM_RISK_WEIGHTS.get(p.upper(), 0.60) for p in programs), default=0.60)

        # Base Learn-to-Rank formula
        priority_score = (
            0.50 * match_score
            + 0.30 * program_risk
            + 0.20 * historical_true_hit_rate
        )

        # SLA boost if nearing breach
        if is_sla_near_breach:
            priority_score += 0.15

        priority_score = min(1.0, max(0.0, priority_score))

        if priority_score >= 0.80 or match_score >= 0.95:
            priority_label = "HIGH"
        elif priority_score >= 0.55:
            priority_label = "MEDIUM"
        else:
            priority_label = "LOW"

        return {
            "priority_score": round(priority_score, 4),
            "priority_label": priority_label,
            "program_risk_factor": round(program_risk, 2),
            "match_confidence": round(match_score, 4)
        }
