"""
Layer 4 — Verdict Synthesis
============================
Reads flattened summary from Layer 2 and Layer 1/3 context
to produce a single execution decision: PROCEED, WARNING, or BLOCK.
"""

status_map = {
    "CRITICAL": 0.0,
    "WARNING": 0.5,
    "SAFE": 1.0,
}


def _score_summary_bucket(items: list[dict]) -> float:
    """Score a flat list of finding dicts (each has a 'severity' key)."""
    scores = []
    for item in items:
        severity = item.get("severity", "WARNING")
        scores.append(status_map.get(severity, 0.5))
    return sum(scores) / len(scores) if scores else 1.0


def compute_dimension_scores(layer2_result: dict) -> dict:
    """
    Derive data_quality and feature_quality scores from the Layer 2 summary.
    summary is {"critical": [...], "warning": [...], "safe": [...]}.
    We split by scope (phase_a vs phase_b) to get two dimension scores.
    """
    summary = layer2_result.get("summary", {})

    all_findings = []
    for bucket in summary.values():
        if isinstance(bucket, list):
            all_findings.extend(bucket)

    phase_a_items = [f for f in all_findings if f.get("scope") == "phase_a"]
    phase_b_items = [f for f in all_findings if f.get("scope") == "phase_b"]

    return {
        "data_quality": _score_summary_bucket(phase_a_items),
        "feature_quality": _score_summary_bucket(phase_b_items),
    }


def apply_penalties(scores: dict, layer2_result: dict) -> tuple[float, list[str]]:
    penalty_multiplier = 1.0
    flags: list[str] = []

    summary = layer2_result.get("summary", {})
    critical_items = summary.get("critical", [])

    if not isinstance(critical_items, list):
        return penalty_multiplier, flags

    for item in critical_items:
        if not isinstance(item, dict):
            continue

        name = str(item.get("test", item.get("group", ""))).lower()

        if "leakage" in name:
            penalty_multiplier *= 0.2
            flags.append("data_leakage")
        elif "overfitting" in name:
            penalty_multiplier *= 0.5
            flags.append("overfitting")
        else:
            penalty_multiplier *= 0.7
            flags.append(name or "critical_issue")

    return penalty_multiplier, flags


def compute_final_score(dim_scores: dict, penalty_multiplier: float) -> float:
    base_score = (
        0.6 * dim_scores["data_quality"]
        + 0.4 * dim_scores["feature_quality"]
    )
    return base_score * penalty_multiplier


def score_to_decision(score: float) -> tuple[str, str]:
    if score >= 0.75:
        return "PROCEED", "HIGH"
    elif score >= 0.5:
        return "WARNING", "MEDIUM"
    else:
        return "BLOCK", "LOW"


def generate_reasoning(dim_scores: dict, flags: list[str], final_score: float) -> list[str]:
    reasoning = []

    reasoning.append(f"Overall system score: {round(final_score, 2)}")

    if dim_scores["data_quality"] < 0.6:
        reasoning.append("Data quality is below acceptable threshold")

    if dim_scores["feature_quality"] < 0.6:
        reasoning.append("Feature quality is weak")

    if flags:
        reasoning.append(f"Critical issues detected: {', '.join(flags)}")

    if final_score >= 0.75:
        reasoning.append("System is stable for modeling")
    elif final_score >= 0.5:
        reasoning.append("Modeling possible with caution")
    else:
        reasoning.append("System is not safe for modeling")

    return reasoning


def generate_layer_4_decision(layer1_result: dict, layer2_result: dict, layer3_result: dict) -> dict:

    dim_scores = compute_dimension_scores(layer2_result)

    penalty_multiplier, flags = apply_penalties(dim_scores, layer2_result)

    final_score = compute_final_score(dim_scores, penalty_multiplier)

    decision, confidence = score_to_decision(final_score)

    reasoning = generate_reasoning(dim_scores, flags, final_score)

    return {
        "final_decision": decision,
        "confidence": confidence,
        "reasoning": reasoning,
    }