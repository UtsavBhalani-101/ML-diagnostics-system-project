import pandas as pd

from .cramer_v import cramers_v


def feature_feature_association_test(df: pd.DataFrame, categorical_cols: list, cardinality_cap: int = 100):
    """
    Detects strong association between categorical features.
    """
    findings = []

    if len(categorical_cols) < 2:
        return findings

    for i in range(len(categorical_cols)):
        for j in range(i + 1, len(categorical_cols)):
            col_a = categorical_cols[i]
            col_b = categorical_cols[j]

            pair_df = df[[col_a, col_b]].dropna()
            if pair_df.empty:
                continue

            if pair_df[col_a].nunique() > cardinality_cap or pair_df[col_b].nunique() > cardinality_cap:
                continue

            score = cramers_v(pair_df[col_a].astype(str), pair_df[col_b].astype(str))

            if score >= 0.95:
                findings.append({
                    "columns": [col_a, col_b],
                    "severity": "CRITICAL",
                    "message": "Near-deterministic categorical association detected",
                    "metrics": {
                        "cramers_v": round(float(score), 4)
                    },
                    "flags": ["redundant_categorical_features"]
                })
            elif score >= 0.8:
                findings.append({
                    "columns": [col_a, col_b],
                    "severity": "WARNING",
                    "message": "Strong categorical association detected",
                    "metrics": {
                        "cramers_v": round(float(score), 4)
                    },
                    "flags": ["high_feature_association"]
                })

    return findings
