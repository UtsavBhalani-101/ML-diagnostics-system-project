import pandas as pd

from .feature_feature_association_test import feature_feature_association_test
from .feature_target_association_test import feature_target_association_test


def run_categorical_phase_b(df: pd.DataFrame, categorical_cols: list, target_col: str):
    """
    Runs Phase B categorical diagnostics.
    """
    results = {
        "feature_feature": [],
        "feature_target": []
    }

    feature_cols = [col for col in categorical_cols if col != target_col]

    try:
        results["feature_feature"] = feature_feature_association_test(df, feature_cols)
    except Exception as e:
        results["feature_feature"] = [{
            "severity": "ERROR",
            "message": str(e)
        }]

    try:
        if target_col in df.columns:
            results["feature_target"] = feature_target_association_test(df, feature_cols, target_col)
    except Exception as e:
        results["feature_target"] = [{
            "severity": "ERROR",
            "message": str(e)
        }]

    return results
