import pandas as pd


def datetime_range_test(series: pd.Series):
    """
    Detects suspiciously narrow or wide datetime ranges.
    """
    clean = pd.to_datetime(series, errors="coerce").dropna()
    n = len(clean)

    if n < 2:
        return {
            "severity": "SAFE",
            "message": "Insufficient variation"
        }

    span_days = float((clean.max() - clean.min()).total_seconds() / 86400)

    flags = []
    severity = "SAFE"

    if span_days <= 0:
        severity = "CRITICAL"
        flags.append("single_timestamp_range")
    elif span_days < 1:
        severity = "WARNING"
        flags.append("very_narrow_time_span")
    elif span_days > 3650:
        severity = "WARNING"
        flags.append("very_wide_time_span")

    return {
        "severity": severity,
        "message": "Datetime range diagnostics",
        "metrics": {
            "range_days": round(span_days, 4)
        },
        "flags": flags
    }
