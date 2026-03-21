import pandas as pd


def mixed_coercion_loss_test(series: pd.Series):
    """
    Measures how much data would be lost if coerced to numeric or datetime.
    """
    clean = series.dropna()

    if len(clean) < 20:
        return {
            "severity": "SAFE",
            "message": "Insufficient data"
        }

    numeric_ratio = float(pd.to_numeric(clean, errors="coerce").notna().mean())
    datetime_ratio = float(pd.to_datetime(clean, errors="coerce").notna().mean())
    best_ratio = max(numeric_ratio, datetime_ratio)
    loss_ratio = 1 - best_ratio

    flags = []

    if loss_ratio > 0.5:
        severity = "CRITICAL"
        flags.append("high_coercion_loss")
    elif loss_ratio > 0.1:
        severity = "WARNING"
        flags.append("partial_coercion_loss")
    else:
        severity = "SAFE"

    preferred_cast = "numeric" if numeric_ratio >= datetime_ratio else "datetime"

    return {
        "severity": severity,
        "message": "Coercion loss diagnostics",
        "metrics": {
            "numeric_parse_ratio": round(numeric_ratio, 4),
            "datetime_parse_ratio": round(datetime_ratio, 4),
            "best_parse_ratio": round(best_ratio, 4),
            "loss_ratio": round(loss_ratio, 4),
            "preferred_cast": preferred_cast
        },
        "flags": flags
    }
