import pandas as pd
import numpy as np


def feature_target_association_test(df: pd.DataFrame, target_col: str):
    """
    Phase B diagnostic.
    Measures strength of association between features and target.
    """

    if target_col not in df.columns:
        return []

    numeric_df = df.select_dtypes(include=[np.number])

    target = pd.to_numeric(df[target_col], errors="coerce")

    if target.isna().all():
        return []

    findings = []

    correlations = numeric_df.corrwith(target).abs()

    for feature, score in correlations.items():
        if feature == target_col:
            continue

        if score >= 0.95:
            findings.append({
                "columns": [feature, target_col],
                "severity": "WARNING",
                "message": "Very strong feature-target association",
                "metrics": {
                    "correlation": round(float(score), 4)
                },
                "flags": ["potential_leakage"]
            })

        elif score >= 0.8:
            findings.append({
                "columns": [feature, target_col],
                "severity": "WARNING",
                "message": "Strong feature-target association",
                "metrics": {
                    "correlation": round(float(score), 4)
                },
                "flags": ["dominant_feature"]
            })

    return findings