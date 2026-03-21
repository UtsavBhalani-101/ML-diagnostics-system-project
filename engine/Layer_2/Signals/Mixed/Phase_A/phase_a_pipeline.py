import pandas as pd

from .mixed_type_inconsistency_test import mixed_type_inconsistency_test
from .mixed_coercion_loss_test import mixed_coercion_loss_test
from .mixed_hidden_missing_test import mixed_hidden_missing_test


MIXED_PHASE_A_TESTS = [
    mixed_type_inconsistency_test,
    mixed_coercion_loss_test,
    mixed_hidden_missing_test,
]


def run_mixed_phase_a(df: pd.DataFrame, mixed_columns: list):
    results = {}

    for col in mixed_columns:
        col_results = {}
        series = df[col]

        for test in MIXED_PHASE_A_TESTS:
            try:
                col_results[test.__name__] = test(series)
            except Exception as e:
                col_results[test.__name__] = {
                    "severity": "ERROR",
                    "message": str(e)
                }

        results[col] = col_results

    return results
