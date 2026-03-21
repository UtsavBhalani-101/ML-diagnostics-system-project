import numpy as np
import pandas as pd
from dataclasses import dataclass, field
from typing import List, Optional, Dict

# * the signals coming are raw data, can't be used directly for decision making
# * and some signals are column level, each col have different signal -- for layer 1 we detect structural issues
# * structural issues are global level
# * so for multiple signals - aggregated (combined to one value) and then decided
# * signal -> aggregate (if needed) -> decision -> result


@dataclass
class TestResult:
    test: str
    status: str
    message: str
    affected_columns: Optional[List[str]] = None
    metrics: Optional[Dict] = None


def validate_data(signals: dict):
    if not isinstance(signals, dict):
        raise ValueError("The data is not in Dict")

    required = [
        "rows", "cols", "global_missing_ratio", "column_missing_ratio",
        "duplicate_ratio", "constant_columns", "constant_ratio",
        "hidden_missing_ratio", "mixed_type_columns", "mixed_ratio"
    ]

    for item in required:
        if item not in signals:
            raise ValueError(f"Signal corrupted: missing key '{item}'")


def test_dataset_size(signals: dict) -> TestResult:
    """Check whether dataset size is structurally adequate."""
    rows = signals["rows"]
    cols = signals["cols"]

    if rows < cols:
        status = "WARNING"
        message = "Dataset has fewer rows than columns; high dimensional structure may cause unstable analysis."
    elif rows < 50:
        status = "CRITICAL"
        message = "Dataset contains extremely few samples; structural reliability is very low."
    elif rows < 500:
        status = "WARNING"
        message = "Dataset has relatively few samples; statistical estimates may be unstable."
    else:
        status = "SAFE"
        message = "Dataset size appears structurally adequate."

    return TestResult(
        test="dataset_size",
        status=status,
        message=message,
        affected_columns=None,
        metrics={"rows": rows, "cols": cols}
    )


def test_global_missing(signals: dict) -> TestResult:
    ratio = signals["global_missing_ratio"]
    percent = ratio * 100

    if percent <= 5:
        status = "SAFE"
        message = "Dataset missingness is low; can be fixed with imputation."
    elif percent <= 15:
        status = "WARNING"
        message = "Dataset has moderate missingness; imputation may be unreliable."
    else:
        status = "CRITICAL"
        message = "Dataset missingness is extreme; statistical measurements are unreliable."

    return TestResult(
        test="global_missing",
        status=status,
        message=message,
        affected_columns=None,
        metrics={"global_missing_ratio": round(ratio, 4)}
    )


def test_column_missing(signals: dict) -> TestResult:
    data = signals["column_missing_ratio"]

    # Guard: no columns with missing data
    if not data or max(data.values(), default=0) == 0:
        return TestResult(
            test="column_missing",
            status="SAFE",
            message="No column-level missing values detected.",
            affected_columns=None,
            metrics={"max_column_missing_ratio": 0.0}
        )

    max_missing = max(data.values())
    worst_col = next((k for k, v in data.items() if v == max_missing), None)
    percent = max_missing * 100

    # Only flag columns that actually have missing values
    affected = [k for k, v in data.items() if v > 0]

    if percent <= 5:
        status = "SAFE"
        message = "Column missingness is low; can be fixed with imputation."
    elif percent <= 15:
        status = "WARNING"
        message = f"Column missingness is moderate (worst: '{worst_col}'); imputation may be unreliable."
    else:
        status = "CRITICAL"
        message = f"Column missingness is high (worst: '{worst_col}'); statistical metrics are unreliable."

    return TestResult(
        test="column_missing",
        status=status,
        message=message,
        affected_columns=affected if affected else None,
        metrics={"max_column_missing_ratio": round(max_missing, 4), "worst_column": worst_col}
    )


def test_duplicates(signals: dict) -> TestResult:
    ratio = signals["duplicate_ratio"]
    percent = ratio * 100

    if percent <= 1:
        status = "SAFE"
        message = "Duplicate rows are negligible; safe to remove without significant data loss."
    elif percent <= 5:
        status = "WARNING"
        message = "Moderate duplicate rows detected; removing them may thin the dataset."
    else:
        status = "CRITICAL"
        message = "High duplicate row presence; removing them will significantly reduce the dataset."

    return TestResult(
        test="duplicates",
        status=status,
        message=message,
        affected_columns=None,
        metrics={"duplicate_ratio": round(ratio, 4)}
    )


def test_constant_columns(signals: dict) -> TestResult:
    cols = signals["constant_columns"]  # list of column names
    ratio = signals["constant_ratio"]

    if ratio == 0 or not cols:
        return TestResult(
            test="constant_columns",
            status="SAFE",
            message="No constant columns detected.",
            affected_columns=None,
            metrics={"constant_ratio": 0.0}
        )

    percent = ratio * 100

    if percent > 30:
        status = "CRITICAL"
        message = f"Many constant columns detected ({len(cols)}); they carry no predictive information."
    else:
        status = "WARNING"
        message = f"Constant column(s) detected ({len(cols)}); they should be dropped before modelling."

    return TestResult(
        test="constant_columns",
        status=status,
        message=message,
        affected_columns=cols,  # already a list from signals.py
        metrics={"constant_ratio": round(ratio, 4), "count": len(cols)}
    )


def test_mixed_columns(signals: dict) -> TestResult:
    cols = signals["mixed_type_columns"]  # list of column names
    ratio = signals["mixed_ratio"]

    if ratio == 0 or not cols:
        return TestResult(
            test="mixed_columns",
            status="SAFE",
            message="No mixed-type columns detected.",
            affected_columns=None,
            metrics={"mixed_ratio": 0.0}
        )

    percent = ratio * 100

    if percent > 20:
        status = "CRITICAL"
        message = f"Many mixed-type columns detected ({len(cols)}); type coercion errors are highly likely."
    else:
        status = "WARNING"
        message = f"Mixed-type column(s) detected ({len(cols)}); manual type correction is recommended."

    return TestResult(
        test="mixed_columns",
        status=status,
        message=message,
        affected_columns=cols,  # already a list from signals.py
        metrics={"mixed_ratio": round(ratio, 4), "count": len(cols)}
    )


def test_hidden_missing(signals: dict) -> TestResult:
    data = signals["hidden_missing_ratio"]

    # Guard: no string columns or all zeros
    if not data or max(data.values(), default=0) == 0:
        return TestResult(
            test="hidden_missing",
            status="SAFE",
            message="No hidden missing values detected.",
            affected_columns=None,
            metrics={"max_hidden_missing_ratio": 0.0}
        )

    max_missing = max(data.values())
    worst_col = next((k for k, v in data.items() if v == max_missing), None)
    percent = max_missing * 100

    affected = [k for k, v in data.items() if v > 0]

    if percent > 20:
        status = "CRITICAL"
        message = f"Widespread hidden missing-value placeholders detected (worst: '{worst_col}')."
    else:
        status = "WARNING"
        message = f"Hidden missing-value placeholders detected (worst: '{worst_col}'); review before imputation."

    return TestResult(
        test="hidden_missing",
        status=status,
        message=message,
        affected_columns=affected if affected else None,
        metrics={"max_hidden_missing_ratio": round(max_missing, 4), "worst_column": worst_col}
    )


def run_logic_extraction(signals: dict) -> list:
    """
    Run all diagnostic tests against the extracted signals.

    Args:
        signals: dict from signals.run_signal_extraction()

    Returns:
        List of TestResult dataclass instances
    """
    validate_data(signals)

    results = [
        test_dataset_size(signals),
        test_global_missing(signals),
        test_column_missing(signals),
        test_duplicates(signals),
        test_constant_columns(signals),
        test_mixed_columns(signals),
        test_hidden_missing(signals),
    ]

    return results


if __name__ == "__main__":
    # Quick smoke test
    sample_signals = {
        "rows": 1000, "cols": 10,
        "global_missing_ratio": 0.03,
        "column_missing_ratio": {"age": 0.1, "income": 0.0},
        "duplicate_ratio": 0.02,
        "constant_columns": [],
        "constant_ratio": 0.0,
        "hidden_missing_ratio": {"name": 0.05},
        "mixed_type_columns": [],
        "mixed_ratio": 0.0,
    }
    for r in run_logic_extraction(sample_signals):
        print(r)