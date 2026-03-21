import os
import sys
import pandas as pd
import traceback
import json

from Backend.file_support_check import load_dataframe_from_file

# Import inference and normalizer
from engine.Layer_2.dtype_schema import infer_dtype_candidates
from engine.Layer_2.apply_normalization import apply_dtype_normalization

from engine.Layer_2.Signals.Numeric.numeric_master_pipeline import run_numeric_master_pipeline
from engine.Layer_2.Signals.Category.categorical_master_pipeline import run_categorical_master_pipeline
from engine.Layer_2.Signals.DateTime.datetime_master_pipeline import run_datetime_master_pipeline
from engine.Layer_2.Signals.Mixed.mixed_master_pipeline import run_mixed_master_pipeline


def convert_numpy_types(obj):
    """
    Recursively convert numpy types to Python native types for JSON serialization.
    """
    import numpy as np
    if isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, dict):
        return {k: convert_numpy_types(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_numpy_types(item) for item in obj]
    elif isinstance(obj, tuple):
        return tuple(convert_numpy_types(item) for item in obj)
    else:
        return obj


def collect_severities(payload) -> list[str]:
    severities = []

    if isinstance(payload, dict):
        if "severity" in payload:
            severities.append(payload["severity"])
        for value in payload.values():
            severities.extend(collect_severities(value))
    elif isinstance(payload, list):
        for item in payload:
            severities.extend(collect_severities(item))

    return severities


def compute_weighted_status(payload) -> str:
    """Computes overall status from nested test outputs."""
    severities = collect_severities(payload)

    if any(sev in {"CRITICAL", "ERROR"} for sev in severities):
        return "CRITICAL"
    if "WARNING" in severities:
        return "WARNING"
    return "SAFE"


def run_pipeline(file_path: str, target_column: str) -> dict:
    """
    Runs Layer 2 pipeline.
    """
    results = {
        "data_loaded": False,
        "overall_status": "SAFE",
        "dtypes": {
            "numeric": {
                "overall_status": "SAFE",
                "phase_a": {},
                "phase_b": {}
            },
            "categorical": {
                "overall_status": "SAFE",
                "phase_a": {},
                "phase_b": {}
            },
            "datetime": {
                "overall_status": "SAFE",
                "phase_a": {},
                "phase_b": {}
            },
            "mixed": {
                "overall_status": "SAFE",
                "phase_a": {},
                "phase_b": {}
            }
        },
        "normalization_report": {},
        "status": "error",
        "message": ""
    }

    try:
        df = load_dataframe_from_file(file_path)
        results["data_loaded"] = True

        # 1. Dtype Schema
        plan = infer_dtype_candidates(df)

        # 2. Apply Normalization
        normalized_df, norm_report = apply_dtype_normalization(df, plan)
        results["normalization_report"] = norm_report

        results["dtypes"]["numeric"] = run_numeric_master_pipeline(normalized_df, target_column)
        results["dtypes"]["categorical"] = run_categorical_master_pipeline(normalized_df, target_column)
        results["dtypes"]["datetime"] = run_datetime_master_pipeline(normalized_df, target_column)

        raw_object_cols = normalized_df.select_dtypes(include=["object", "string"]).columns.tolist()
        category_cols = [
            col for col in normalized_df.columns
            if str(normalized_df[col].dtype) == "category"
        ]
        datetime_cols = normalized_df.select_dtypes(include=["datetime64[ns]", "datetime64[ns, UTC]", "datetimetz"]).columns.tolist()
        mixed_cols = sorted(
            set(raw_object_cols + norm_report.get("flagged_mixed_numeric", []))
            - set(category_cols)
            - set(datetime_cols)
        )
        results["dtypes"]["mixed"] = run_mixed_master_pipeline(normalized_df, mixed_cols)

        # Evaluate final overall status across all dtypes globally
        all_global_statuses = [payload["overall_status"] for payload in results["dtypes"].values()]

        if "CRITICAL" in all_global_statuses:
            results["overall_status"] = "CRITICAL"
        elif "WARNING" in all_global_statuses:
            results["overall_status"] = "WARNING"
        else:
            results["overall_status"] = "SAFE"

        results["status"] = "success"
        
        return convert_numpy_types(results)

    except Exception as e:
        traceback.print_exc()
        results["status"] = "error"
        results["message"] = str(e)
        return results
