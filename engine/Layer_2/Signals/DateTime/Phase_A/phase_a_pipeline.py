import pandas as pd

from .datetime_missing_test import datetime_missing_test
from .datetime_range_test import datetime_range_test
from .datetime_granularity_test import datetime_granularity_test
from .datetime_monotonicity_test import datetime_monotonicity_test


DATETIME_PHASE_A_TESTS = [
    datetime_missing_test,
    datetime_range_test,
    datetime_granularity_test,
    datetime_monotonicity_test,
]


def run_datetime_phase_a(df: pd.DataFrame, datetime_columns: list):
    results = {}

    for col in datetime_columns:
        col_results = {}
        series = df[col]

        for test in DATETIME_PHASE_A_TESTS:
            try:
                col_results[test.__name__] = test(series)
            except Exception as e:
                col_results[test.__name__] = {
                    "severity": "ERROR",
                    "message": str(e)
                }

        results[col] = col_results

    return results
