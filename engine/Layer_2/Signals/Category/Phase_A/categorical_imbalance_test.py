import math
import pandas as pd


def categorical_imbalance_test(series: pd.Series):
    """
    Detects dominant classes and low distribution entropy in categorical data.
    """
    clean = series.dropna().astype(str).str.strip()
    n = len(clean)

    if n < 20 or clean.nunique() < 2:
        return {
            "severity": "SAFE",
            "message": "Insufficient variation"
        }

    value_ratios = clean.value_counts(normalize=True)
    top_ratio = value_ratios.iloc[0]
    entropy = -(value_ratios * value_ratios.map(lambda x: 0 if x == 0 else math.log2(x))).sum()
    normalized_entropy = entropy / math.log2(len(value_ratios)) if len(value_ratios) > 1 else 0

    flags = []
    severity = "SAFE"

    if top_ratio > 0.95:
        severity = "CRITICAL"
        flags.append("single_category_dominance")
    elif top_ratio > 0.8 or normalized_entropy < 0.3:
        severity = "WARNING"
        flags.append("high_class_imbalance")

    return {
        "severity": severity,
        "message": "Categorical imbalance diagnostics",
        "metrics": {
            "top_category_ratio": round(float(top_ratio), 4),
            "normalized_entropy": round(float(normalized_entropy), 4),
            "category_count": int(len(value_ratios))
        },
        "flags": flags
    }
