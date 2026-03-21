import numpy as np
import pandas as pd


def numeric_id_detection_test(col: pd.Series):
    """
    Detects whether a numeric column behaves like an ID.
    """

    data = pd.to_numeric(col, errors="coerce").dropna()
    n = len(data)

    if n < 20:
        return {
            "severity": "SAFE",
            "message": "Insufficient data"
        }

    unique_count = data.nunique()
    unique_ratio = unique_count / n

    # check integer-like
    is_integer_like = np.allclose(data % 1, 0, atol=1e-5)

    # --- ID detection logic ---
    if unique_ratio > 0.98 and is_integer_like:
        sorted_vals = np.sort(data.unique())
        diffs = np.diff(sorted_vals)

        # sequential check
        is_sequential = len(diffs) > 0 and np.allclose(diffs, 1, atol=1e-5)

        if is_sequential:
            return {
                "severity": "WARNING",
                "message": "Column behaves like sequential ID",
                "metrics": {
                    "unique_ratio": round(unique_ratio, 4)
                }
            }

        return {
            "severity": "WARNING",
            "message": "Column behaves like identifier (high uniqueness)",
            "metrics": {
                "unique_ratio": round(unique_ratio, 4)
            }
        }

    return {
        "severity": "SAFE",
        "message": "Column does not resemble ID"
    }