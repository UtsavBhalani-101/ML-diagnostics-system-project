import pandas as pd
import numpy as np
from scipy.stats import skew, kurtosis


def numeric_distribution_summary(col: pd.Series, col_name: str):
    """
    Extracts statistical summary signals for a numeric column.
    Used by Phase A diagnostics.
    """

    clean = pd.to_numeric(col, errors="coerce").dropna()
    n = len(clean)

    if n < 20 or clean.nunique() < 2:
        return {
            "column": col_name,
            "valid": False,
            "reason": "insufficient_variation"
        }

    signals = {
        "count": int(n),
        "min": float(clean.min()),
        "max": float(clean.max()),
        "mean": float(clean.mean()),
        "std": float(clean.std()),
        "skew": round(float(skew(clean)), 2),
        "kurtosis": round(float(kurtosis(clean)), 2),
        "unique_count": int(clean.nunique()),
        "unique_ratio": round(clean.nunique() / n, 3),
    }

    # simple structural flags (NOT semantic guesses)
    flags = []

    # integer-like check
    if np.allclose(clean % 1, 0, atol=1e-5):
        flags.append("integer_like")

    # skew flags
    if signals["skew"] > 1:
        flags.append("right_skewed")
    elif signals["skew"] < -1:
        flags.append("left_skewed")

    # dispersion
    if signals["std"] > abs(signals["mean"]):
        flags.append("high_variance")

    if signals["std"] < 0.1 * abs(signals["mean"]):
        flags.append("low_variance")

    # kurtosis
    if signals["kurtosis"] > 3:
        flags.append("heavy_tail")
    elif signals["kurtosis"] < -1:
        flags.append("flat_distribution")

    # monotonic
    if clean.is_monotonic_increasing or clean.is_monotonic_decreasing:
        flags.append("monotonic")

    return {
        "column": col_name,
        "valid": True,
        "signals": signals,
        "flags": flags
    }