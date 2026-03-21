import pandas as pd


HIDDEN_MISSING_TOKENS = {"na", "n/a", "null", "none", "unknown", "?", "-", "", " "}


def categorical_missing_test(series: pd.Series):
    """
    Detects explicit and implicit missingness in categorical columns.
    """
    n = len(series)
    if n == 0:
        return {
            "severity": "SAFE",
            "message": "Insufficient data"
        }

    explicit_missing_ratio = float(series.isna().mean())

    clean_strings = series.dropna().astype(str).str.strip().str.lower()
    implicit_missing_ratio = float(clean_strings.isin(HIDDEN_MISSING_TOKENS).mean()) if len(clean_strings) else 0.0
    total_missing_ratio = explicit_missing_ratio + implicit_missing_ratio

    flags = []
    severity = "SAFE"

    if implicit_missing_ratio > 0:
        flags.append("hidden_missing_values")
    if explicit_missing_ratio > 0:
        flags.append("null_values_present")

    if total_missing_ratio > 0.2:
        severity = "CRITICAL"
    elif total_missing_ratio > 0.05:
        severity = "WARNING"

    return {
        "severity": severity,
        "message": "Categorical missingness diagnostics",
        "metrics": {
            "explicit_missing_ratio": round(explicit_missing_ratio, 4),
            "implicit_missing_ratio": round(implicit_missing_ratio, 4),
            "total_missing_ratio": round(total_missing_ratio, 4)
        },
        "flags": flags
    }
