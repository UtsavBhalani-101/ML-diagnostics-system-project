import pandas as pd


def categorical_rare_categories_test(series: pd.Series, rarity_threshold: float = 0.01):
    """
    Detects a heavy presence of rare categories.
    """
    clean = series.dropna().astype(str).str.strip()
    n = len(clean)

    if n < 20 or clean.nunique() < 2:
        return {
            "severity": "SAFE",
            "message": "Insufficient variation"
        }

    value_ratios = clean.value_counts(normalize=True)
    rare_mask = value_ratios < rarity_threshold
    rare_count = int(rare_mask.sum())
    rare_ratio = rare_count / len(value_ratios) if len(value_ratios) else 0

    flags = []
    severity = "SAFE"

    if rare_ratio > 0.5 and rare_count >= 5:
        severity = "WARNING"
        flags.append("many_rare_categories")
    elif rare_count > 0:
        flags.append("rare_categories_present")

    return {
        "severity": severity,
        "message": "Rare category diagnostics",
        "metrics": {
            "rare_category_count": rare_count,
            "rare_category_ratio": round(float(rare_ratio), 4),
            "rarity_threshold": rarity_threshold
        },
        "flags": flags
    }
