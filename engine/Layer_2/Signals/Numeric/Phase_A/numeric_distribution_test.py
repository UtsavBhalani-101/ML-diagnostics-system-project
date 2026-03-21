import pandas as pd
import numpy as np


def numeric_distribution_test(col: pd.Series):
    """
    Detects distribution issues in numeric columns:
    skewness, scale distortion, sparsity.
    """

    clean = pd.to_numeric(col, errors="coerce").dropna()
    n = len(clean)

    if n < 20 or clean.nunique() < 2:
        return {
            "severity": "SAFE",
            "message": "Insufficient variation"
        }

    # --- compute signals ---
    q75, q25 = clean.quantile([0.75, 0.25])
    iqr = q75 - q25
    data_range = clean.max() - clean.min()

    skewness = clean.skew()
    sparsity_ratio = (clean == 0).mean()

    # range distortion
    if iqr > 0:
        range_ratio = data_range / iqr
    else:
        range_ratio = np.inf if data_range > 0 else 0

    # --- flags ---
    issues = []

    if abs(skewness) > 1:
        issues.append("skewed_distribution")

    if range_ratio > 20:
        issues.append("scale_distortion")

    if sparsity_ratio > 0.8:
        issues.append("high_zero_concentration")

    # --- severity ---
    if len(issues) >= 2:
        severity = "WARNING"
    else:
        severity = "SAFE"

    return {
        "severity": severity,
        "message": "Numeric distribution check",
        "metrics": {
            "skewness": round(float(skewness), 3),
            "range_ratio": round(float(range_ratio), 2),
            "sparsity_ratio": round(float(sparsity_ratio), 3)
        },
        "flags": issues
    }