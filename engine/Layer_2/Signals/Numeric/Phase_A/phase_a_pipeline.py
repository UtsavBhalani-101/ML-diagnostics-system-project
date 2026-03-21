# phase_a_pipeline.py

import pandas as pd

# import all tests
from .numeric_as_categorical_test import numeric_as_categorical_test
from .numeric_concentration_test import numeric_concentration_test
from .numeric_distribution_test import numeric_distribution_test
from .numeric_id_detection_test import numeric_id_detection_test
from .numeric_outlier_test import numeric_outlier_test
from .numeric_scale_test import numeric_scale_test


NUMERIC_PHASE_A_TESTS = [
    numeric_as_categorical_test,
    numeric_concentration_test,
    numeric_distribution_test,
    numeric_id_detection_test,
    numeric_outlier_test,
    numeric_scale_test,
]


def run_numeric_phase_a(df: pd.DataFrame, numeric_columns: list):
    """
    Runs Phase A diagnostics on numeric columns.

    Returns:
        dict: {
            column_name: {
                test_name: result
            }
        }
    """

    results = {}

    for col in numeric_columns:
        col_results = {}

        series = df[col]

        for test in NUMERIC_PHASE_A_TESTS:
            try:
                output = test(series)
                col_results[test.__name__] = output
            except Exception as e:
                col_results[test.__name__] = {
                    "severity": "ERROR",
                    "message": str(e)
                }

        results[col] = col_results

    return results