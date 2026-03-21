import pandas as pd


def datetime_monotonicity_test(series: pd.Series):
    """
    Detects whether timestamps follow a monotonic ordering.
    """
    clean = pd.to_datetime(series, errors="coerce").dropna()

    if len(clean) < 3:
        return {
            "severity": "SAFE",
            "message": "Insufficient variation"
        }

    is_increasing = clean.is_monotonic_increasing
    is_decreasing = clean.is_monotonic_decreasing

    severity = "SAFE" if (is_increasing or is_decreasing) else "WARNING"

    return {
        "severity": severity,
        "message": "Datetime monotonicity diagnostics",
        "metrics": {
            "monotonic_increasing": bool(is_increasing),
            "monotonic_decreasing": bool(is_decreasing)
        },
        "flags": [] if severity == "SAFE" else ["non_monotonic_time_order"]
    }
