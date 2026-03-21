import pandas as pd


def numeric_correlation_test(df: pd.DataFrame, numeric_cols: list):
    """
    Detects high correlation between numeric features.
    """

    if len(numeric_cols) < 2:
        return []

    corr_matrix = df[numeric_cols].corr()

    results = []

    for i in range(len(numeric_cols)):
        for j in range(i + 1, len(numeric_cols)):
            col1 = numeric_cols[i]
            col2 = numeric_cols[j]

            corr_val = corr_matrix.loc[col1, col2]

            if abs(corr_val) > 0.9:
                results.append({
                    "columns": [col1, col2],
                    "correlation": round(float(corr_val), 3),
                    "severity": "WARNING",
                    "message": "High correlation detected"
                })

    return results
