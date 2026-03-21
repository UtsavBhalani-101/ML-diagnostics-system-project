import pandas as pd


def mixed_type_inconsistency_test(series: pd.Series):
    """
    Detects heterogeneous Python-level value types in a column.
    """
    clean = series.dropna()

    if len(clean) < 20:
        return {
            "severity": "SAFE",
            "message": "Insufficient data"
        }

    observed_types = sorted({type(value).__name__ for value in clean})
    type_count = len(observed_types)

    if type_count >= 3:
        severity = "CRITICAL"
    elif type_count == 2:
        severity = "WARNING"
    else:
        severity = "SAFE"

    return {
        "severity": severity,
        "message": "Mixed-type inconsistency diagnostics",
        "metrics": {
            "observed_type_count": type_count,
            "observed_types": observed_types
        },
        "flags": ["heterogeneous_value_types"] if type_count > 1 else []
    }
