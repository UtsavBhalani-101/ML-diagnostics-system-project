import pandas as pd

def numeric_as_categorical_test(series: pd.Series):
    """
    Detects numeric columns that behave like categorical variables.
    """

    clean = pd.to_numeric(series, errors="coerce").dropna()
    n = len(clean)

    if n < 20:
        return {
            "severity": "SAFE",
            "message": "Insufficient data"
        }

    unique_count = clean.nunique()
    unique_ratio = unique_count / n

    # Heuristic
    if unique_count <= 10 and unique_ratio < 0.1:
        return {
            "severity": "WARNING",
            "message": "Numeric column behaves like categorical",
            "metrics": {
                "unique_count": unique_count,
                "unique_ratio": round(unique_ratio, 4)
            }
        }

    return {
        "severity": "SAFE",
        "message": "Numeric column behaves normally"
    }