import pandas as pd


def categorical_cardinality_test(series: pd.Series):
    """
    Detects categorical columns with excessive cardinality.
    """
    clean = series.dropna().astype(str).str.strip()
    n = len(clean)

    if n < 20:
        return {
            "severity": "SAFE",
            "message": "Insufficient data"
        }

    unique_count = clean.nunique()
    unique_ratio = unique_count / n if n > 0 else 0

    flags = []
    severity = "SAFE"

    if unique_ratio > 0.9:
        severity = "CRITICAL"
        flags.append("near_unique_categories")
    elif unique_count > 100 or unique_ratio > 0.5:
        severity = "WARNING"
        flags.append("high_cardinality")

    return {
        "severity": severity,
        "message": "Categorical cardinality diagnostics",
        "metrics": {
            "unique_count": int(unique_count),
            "unique_ratio": round(float(unique_ratio), 4)
        },
        "flags": flags
    }
