import pandas as pd

from .categorical_cardinality_test import categorical_cardinality_test
from .categorical_imbalance_test import categorical_imbalance_test
from .categorical_missing_test import categorical_missing_test
from .categorical_rare_categories_test import categorical_rare_categories_test


CATEGORICAL_PHASE_A_TESTS = [
    categorical_cardinality_test,
    categorical_imbalance_test,
    categorical_missing_test,
    categorical_rare_categories_test,
]


def run_categorical_phase_a(df: pd.DataFrame, categorical_columns: list):
    """
    Runs Phase A diagnostics on categorical columns.
    """
    results = {}

    for col in categorical_columns:
        col_results = {}
        series = df[col]

        for test in CATEGORICAL_PHASE_A_TESTS:
            try:
                col_results[test.__name__] = test(series)
            except Exception as e:
                col_results[test.__name__] = {
                    "severity": "ERROR",
                    "message": str(e)
                }

        results[col] = col_results

    return results
