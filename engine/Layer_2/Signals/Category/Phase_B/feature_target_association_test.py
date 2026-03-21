import pandas as pd
from sklearn.metrics import mutual_info_score


def feature_target_association_test(df: pd.DataFrame, categorical_cols: list, target_col: str):
    """
    Measures association between categorical features and the target.
    """
    if target_col not in df.columns:
        return []

    findings = []
    target = df[target_col]
    target_is_numeric = pd.api.types.is_numeric_dtype(target)

    for feature in categorical_cols:
        if feature == target_col:
            continue

        pair_df = df[[feature, target_col]].dropna()
        if pair_df.empty or pair_df[feature].nunique() <= 1:
            continue

        x = pair_df[feature].astype(str)
        y = pair_df[target_col]

        if target_is_numeric:
            grouped = y.groupby(x)
            overall_mean = y.mean()
            ss_between = sum(len(group) * (group.mean() - overall_mean) ** 2 for _, group in grouped)
            ss_total = float(((y - overall_mean) ** 2).sum())
            score = (ss_between / ss_total) if ss_total > 0 else 0.0
            metric_name = "correlation_ratio"
        else:
            y = y.astype(str)
            mi = mutual_info_score(x, y)
            hx = mutual_info_score(x, x)
            hy = mutual_info_score(y, y)
            score = (2 * mi / (hx + hy)) if (hx + hy) > 0 else 0.0
            metric_name = "normalized_mutual_information"

        if score >= 0.95:
            findings.append({
                "columns": [feature, target_col],
                "severity": "CRITICAL",
                "message": "Near-deterministic feature-target association detected",
                "metrics": {
                    metric_name: round(float(score), 4)
                },
                "flags": ["potential_target_leakage"]
            })
        elif score >= 0.8:
            findings.append({
                "columns": [feature, target_col],
                "severity": "WARNING",
                "message": "Strong feature-target association detected",
                "metrics": {
                    metric_name: round(float(score), 4)
                },
                "flags": ["dominant_categorical_signal"]
            })

    return findings
