import pandas as pd

from .time_target_dependency_test import time_target_dependency_test


def run_datetime_phase_b(df: pd.DataFrame, datetime_columns: list, target_col: str):
    results = {
        "feature_target": []
    }

    try:
        if target_col in df.columns:
            results["feature_target"] = time_target_dependency_test(df, datetime_columns, target_col)
    except Exception as e:
        results["feature_target"] = [{
            "severity": "ERROR",
            "message": str(e)
        }]

    return results
