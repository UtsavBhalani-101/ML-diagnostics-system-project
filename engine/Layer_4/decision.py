def extract_score_from_summary(summary):
    scores = []
    
    for category in summary.values():
        for item in category:
            status = item.get("status", "WARNING")
            scores.append(status_map.get(status, 0.5))
    
    return sum(scores) / len(scores) if scores else 0.5


def compute_dimension_scores(layer2_result):
    phase_a_score = extract_score_from_summary(layer2_result.get("phase_a", {}))
    phase_b_score = extract_score_from_summary(layer2_result.get("phase_b", {}))

    # crude but better than nothing
    return {
        "data_quality": phase_a_score,
        "feature_quality": phase_b_score
    }
    
def apply_penalties(scores, layer2_result):
    penalty_multiplier = 1.0
    flags = []

    summary = layer2_result.get("summary", {})

    for category in summary.values():
        for item in category:
            if item.get("status") == "CRITICAL":
                name = item.get("name", "").lower()

                if "leakage" in name:
                    penalty_multiplier *= 0.2
                    flags.append("data_leakage")

                elif "overfitting" in name:
                    penalty_multiplier *= 0.5
                    flags.append("overfitting")

                else:
                    penalty_multiplier *= 0.7
                    flags.append(name)

    return penalty_multiplier, flags

def compute_final_score(dim_scores, penalty_multiplier):
    base_score = (
        0.6 * dim_scores["data_quality"] +
        0.4 * dim_scores["feature_quality"]
    )

    return base_score * penalty_multiplier

def score_to_decision(score):
    if score >= 0.75:
        return "PROCEED", "HIGH"
    elif score >= 0.5:
        return "WARNING", "MEDIUM"
    else:
        return "BLOCK", "LOW"
    
def generate_reasoning(dim_scores, flags, final_score):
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

def generate_layer_4_decision(layer1_result, layer2_result, layer3_result):

    dim_scores = compute_dimension_scores(layer2_result)

    penalty_multiplier, flags = apply_penalties(dim_scores, layer2_result)

    final_score = compute_final_score(dim_scores, penalty_multiplier)

    decision, confidence = score_to_decision(final_score)

    reasoning = generate_reasoning(dim_scores, flags, final_score)

    return {
        "final_decision": decision,
        "confidence": confidence,
        "reasoning": reasoning
    }