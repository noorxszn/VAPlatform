"""
Prioritization engine.

Produces a project-defined, explainable priority score (0-100) -- NOT
represented as an industry standard (proposal Section 18 flags this risk
explicitly). Every component of the score is returned alongside the total
so the UI can show a breakdown, and manual overrides require a mandatory
reason (enforced in the finding status/severity API, not here).
"""
from dataclasses import dataclass, field
from typing import Optional

# Weights are intentionally simple and documented so the score is auditable,
# not a black box. Tune here only, never inline elsewhere.
WEIGHTS = {
    "cvss": 0.35,
    "kev": 0.25,
    "epss": 0.20,
    "asset_criticality": 0.15,
    "analyst_confidence": 0.05,
}


@dataclass
class PriorityBreakdown:
    total_score: float
    components: dict = field(default_factory=dict)
    explanation: str = ""


def compute_priority_score(
    cvss_score: Optional[float],
    is_kev: bool,
    epss_score: Optional[float],
    asset_criticality: int,  # 1-5
    analyst_confidence: float = 0.7,  # 0-1, defaults to a moderate confidence
) -> PriorityBreakdown:
    cvss_component = (cvss_score or 0) / 10 * 100 * WEIGHTS["cvss"]
    kev_component = (100 if is_kev else 0) * WEIGHTS["kev"]
    epss_component = (epss_score or 0) * 100 * WEIGHTS["epss"]
    criticality_component = (asset_criticality / 5) * 100 * WEIGHTS["asset_criticality"]
    confidence_component = analyst_confidence * 100 * WEIGHTS["analyst_confidence"]

    total = round(
        cvss_component + kev_component + epss_component + criticality_component + confidence_component, 1
    )

    components = {
        "cvss": round(cvss_component, 1),
        "kev": round(kev_component, 1),
        "epss": round(epss_component, 1),
        "asset_criticality": round(criticality_component, 1),
        "analyst_confidence": round(confidence_component, 1),
    }

    explanation = (
        f"Score {total}/100 = "
        f"CVSS {cvss_score or 0}/10 (contributes {components['cvss']}) + "
        f"KEV {'yes' if is_kev else 'no'} (contributes {components['kev']}) + "
        f"EPSS {round((epss_score or 0) * 100, 1)}% (contributes {components['epss']}) + "
        f"asset criticality {asset_criticality}/5 (contributes {components['asset_criticality']}) + "
        f"analyst confidence {round(analyst_confidence * 100)}% (contributes {components['analyst_confidence']}). "
        f"This is a project-defined score, not an industry-standard metric."
    )

    return PriorityBreakdown(total_score=total, components=components, explanation=explanation)
