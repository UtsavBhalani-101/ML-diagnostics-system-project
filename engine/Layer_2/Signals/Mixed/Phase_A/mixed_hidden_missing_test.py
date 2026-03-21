import pandas as pd


HIDDEN_MISSING_TOKENS = {"na", "n/a", "null", "none", "unknown", "?", "-", "", " "}


def mixed_hidden_missing_test(series: pd.Series):
    """
    Detects hidden missing placeholders in mixed/object columns.
    """
    clean = series.dropna().astype(str).str.strip().str.lower()

    if len(clean) < 20:
        return {
            "severity": "SAFE",
            "message": "Insufficient data"
        }

    hidden_missing_ratio = float(clean.isin(HIDDEN_MISSING_TOKENS).mean())

    if hidden_missing_ratio > 0.2:
        severity = "CRITICAL"
    elif hidden_missing_ratio > 0:
        severity = "WARNING"
    else:
        severity = "SAFE"

    return {
        "severity": severity,
        "message": "Hidden missing-value diagnostics",
        "metrics": {
            "hidden_missing_ratio": round(hidden_missing_ratio, 4)
        },
        "flags": ["hidden_missing_values"] if hidden_missing_ratio > 0 else []
    }
