"""
Layer 4 — Verdict Synthesis (Fixed & Stable)
============================================

Produces final decision: PROCEED, WARNING, BLOCK
based on Layer 2 aggregated signals.

Fixes:
- Removed multiplicative penalty (no exponential collapse)
- Added bounded additive penalties
- Ensured SAFE inputs never become BLOCK incorrectly
"""

# -----------------------------
# Severity mapping
# -----------------------------
status_map = {
    "CRITICAL": 0.0,
    "WARNING": 0.5,
    "SAFE": 1.0,
}


# -----------------------------
# Score helpers
# -----------------------------
def _score_summary_bucket(items: list[dict]) -> float:
    """Average score of findings."""
    if not items:
        return 1.0

    scores = []
    for item in items:
        severity = item.get("severity", "WARNING")
        scores.append(status_map.get(severity, 0.5))

    return sum(scores) / len(scores)


# -----------------------------
# Dimension scoring
# -----------------------------
def compute_dimension_scores(layer2_result: dict) -> dict:
    """
    Compute:
    - data_quality (Phase A)
    - feature_quality (Phase B)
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


# -----------------------------
# Penalty system (FIXED)
# -----------------------------
def apply_penalties(layer2_result: dict) -> tuple[float, list[str]]:
    """
    Additive penalty system (bounded).
    Prevents exponential score collapse.
    """

    penalty = 0.0
    flags: list[str] = []

    summary = layer2_result.get("summary", {})
    critical_items = summary.get("critical", [])

    if not isinstance(critical_items, list):
        return 0.0, flags

    for item in critical_items:
        if not isinstance(item, dict):
            continue

        name = str(item.get("test", item.get("group", ""))).lower()

        if "leakage" in name:
            penalty += 0.4
            flags.append("data_leakage")

        elif "overfitting" in name:
            penalty += 0.2
            flags.append("overfitting")

        else:
            penalty += 0.1
            flags.append(name or "critical_issue")

    # 🔥 HARD CAP (prevents collapse)
    penalty = min(penalty, 0.5)

    return penalty, flags


# -----------------------------
# Final score computation
# -----------------------------
def compute_final_score(dim_scores: dict, penalty: float) -> float:
    """
    Weighted score minus penalty.
    """

    base_score = (
        0.6 * dim_scores["data_quality"]
        + 0.4 * dim_scores["feature_quality"]
    )

    final_score = base_score - penalty

    # clamp to [0, 1]
    return max(0.0, min(1.0, final_score))


# -----------------------------
# Decision mapping
# -----------------------------
def score_to_decision(score: float) -> tuple[str, str]:
    """
    Convert score → decision + confidence
    """

    if score >= 0.75:
        return "PROCEED", "HIGH"

    elif score >= 0.5:
        return "WARNING", "MEDIUM"

    else:
        return "BLOCK", "LOW"


# -----------------------------
# Reasoning generation
# -----------------------------
def generate_reasoning(
    dim_scores: dict,
    flags: list[str],
    final_score: float
) -> list[str]:

    reasoning = []

    reasoning.append(f"Overall system score: {round(final_score, 2)}")

    # Data quality insight
    if dim_scores["data_quality"] < 0.6:
        reasoning.append("Data quality is below acceptable threshold")

    # Feature quality insight
    if dim_scores["feature_quality"] < 0.6:
        reasoning.append("Feature relationships are weak or unstable")

    # Critical flags
    if flags:
        reasoning.append(f"Critical issues detected: {', '.join(flags)}")

    # Final interpretation
    if final_score >= 0.75:
        reasoning.append("System is stable for modeling")

    elif final_score >= 0.5:
        reasoning.append("Modeling is possible but results may be unreliable")

    else:
        reasoning.append("System is not safe for modeling")

    return reasoning


# -----------------------------
# MAIN ENTRY
# -----------------------------
def generate_layer_4_decision(
    layer1_result: dict,
    layer2_result: dict,
    layer3_result: dict
) -> dict:
    """
    Final decision synthesis
    """

    # 1. Compute dimension scores
    dim_scores = compute_dimension_scores(layer2_result)

    # 2. Apply penalties
    penalty, flags = apply_penalties(layer2_result)

    # 3. Final score
    final_score = compute_final_score(dim_scores, penalty)

    # 4. Decision
    decision, confidence = score_to_decision(final_score)

    # 5. Reasoning
    reasoning = generate_reasoning(dim_scores, flags, final_score)

    return {
        "final_decision": decision,
        "confidence": confidence,
        "score": round(final_score, 3),
        "penalty": round(penalty, 3),
        "dimension_scores": dim_scores,
        "reasoning": reasoning,
    }