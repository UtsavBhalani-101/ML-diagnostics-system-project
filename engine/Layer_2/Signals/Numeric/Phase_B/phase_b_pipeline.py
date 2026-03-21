
import pandas as pd

from .numeric_correlation_test import numeric_correlation_test
from .feature_target_association_test import feature_target_association_test


def run_phase_b(df: pd.DataFrame, target_col: str):
    """
    Runs Phase B diagnostics:
    - Feature ↔ Feature relationships
    - Feature ↔ Target relationships
    """

    results = {
        "feature_feature": [],
        "feature_target": []
    }

    # --- identify numeric columns ---
    numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()

    if target_col not in df.columns:
        return {"error": "Target column not found"}

    # remove target from feature list
    feature_cols = [col for col in numeric_cols if col != target_col]

    # --- Feature ↔ Feature ---
    try:
        ff_results = numeric_correlation_test(df, feature_cols)
        results["feature_feature"] = ff_results
    except Exception as e:
        results["feature_feature"] = [{
            "severity": "ERROR",
            "message": str(e)
        }]

    # --- Feature ↔ Target ---
    try:
        ft_results = feature_target_association_test(df, target_col)
        results["feature_target"] = ft_results
    except Exception as e:
        results["feature_target"] = [{
            "severity": "ERROR",
            "message": str(e)
        }]

    return results