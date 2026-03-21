import pandas as pd
import numpy as np


def numeric_outlier_test(col: pd.Series):
    """
    Phase A numeric diagnostic.
    Detects presence and concentration of extreme values using IQR.
    """

    clean = pd.to_numeric(col, errors="coerce").dropna()
    n = len(clean)

    if n < 20 or clean.nunique() < 2:
        return {
            "severity": "SAFE",
            "message": "Insufficient variation"
        }

    # --- IQR method ---
    q1 = clean.quantile(0.25)
    q3 = clean.quantile(0.75)
    iqr = q3 - q1

    lower_bound = q1 - 1.5 * iqr
    upper_bound = q3 + 1.5 * iqr

    outliers = (clean < lower_bound) | (clean > upper_bound)
    outlier_ratio = outliers.mean()

    # --- severity ---
    if outlier_ratio > 0.1:
        severity = "WARNING"
    elif outlier_ratio > 0.02:
        severity = "WARNING"
    else:
        severity = "SAFE"

    return {
        "severity": severity,
        "message": "Outlier detection using IQR",
        "metrics": {
            "outlier_ratio": round(float(outlier_ratio), 4),
            "lower_bound": round(float(lower_bound), 3),
            "upper_bound": round(float(upper_bound), 3)
        },
        "flags": ["outliers_present"] if outlier_ratio > 0 else []
    }