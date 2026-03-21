import pandas as pd


def numeric_concentration_test(col: pd.Series):
    """
    Phase A numeric diagnostic.
    Detects constant and highly concentrated columns.
    """

    clean = pd.to_numeric(col, errors="coerce").dropna()
    n = len(clean)

    if n < 20:
        return {
            "severity": "SAFE",
            "message": "Insufficient data"
        }

    counts = clean.value_counts(normalize=True)
    top_ratio = counts.iloc[0]
    unique_count = clean.nunique()

    flags = []

    # constant column
    if unique_count == 1:
        flags.append("constant_column")

    # near-constant
    elif top_ratio > 0.95:
        flags.append("near_constant")

    # dominant value
    elif top_ratio > 0.7:
        flags.append("high_value_dominance")

    severity = "WARNING" if flags else "SAFE"

    return {
        "severity": severity,
        "message": "Value concentration diagnostics",
        "metrics": {
            "top_value_ratio": round(float(top_ratio), 4),
            "unique_count": int(unique_count)
        },
        "flags": flags
    }