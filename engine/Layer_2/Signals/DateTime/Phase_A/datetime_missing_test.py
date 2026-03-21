import pandas as pd


def datetime_missing_test(series: pd.Series):
    """
    Detects missingness in datetime columns.
    """
    n = len(series)
    if n == 0:
        return {
            "severity": "SAFE",
            "message": "Insufficient data"
        }

    missing_ratio = float(series.isna().mean())

    if missing_ratio > 0.2:
        severity = "CRITICAL"
    elif missing_ratio > 0.05:
        severity = "WARNING"
    else:
        severity = "SAFE"

    return {
        "severity": severity,
        "message": "Datetime missingness diagnostics",
        "metrics": {
            "missing_ratio": round(missing_ratio, 4)
        },
        "flags": ["missing_timestamps"] if missing_ratio > 0 else []
    }
