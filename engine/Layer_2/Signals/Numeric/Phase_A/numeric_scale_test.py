import pandas as pd
import numpy as np


def numeric_scale_test(col: pd.Series):
    """
    Phase A numeric diagnostic.
    Detects scale issues and repeated extreme values.
    """

    clean = pd.to_numeric(col, errors="coerce").dropna()
    n = len(clean)

    if n < 20 or clean.nunique() < 2:
        return {
            "severity": "SAFE",
            "message": "Insufficient variation"
        }

    # --- basic stats ---
    q1 = clean.quantile(0.25)
    q3 = clean.quantile(0.75)
    iqr = q3 - q1
    data_range = clean.max() - clean.min()

    # --- scale ratio ---
    range_ratio = data_range / iqr if iqr > 0 else np.inf

    # --- repeated extreme values ---
    counts = clean.value_counts()
    repeated_extremes = []

    for val, count in counts.items():
        if count > 1 and abs(val) > q3 + 3 * iqr:
            repeated_extremes.append(val)

    # --- flags ---
    flags = []

    if range_ratio > 20:
        flags.append("scale_distortion")

    if repeated_extremes:
        flags.append("repeated_extreme_values")

    # --- severity ---
    severity = "WARNING" if flags else "SAFE"

    return {
        "severity": severity,
        "message": "Numeric scale diagnostics",
        "metrics": {
            "range_ratio": round(float(range_ratio), 2),
            "num_repeated_extremes": len(repeated_extremes)
        },
        "flags": flags
    }