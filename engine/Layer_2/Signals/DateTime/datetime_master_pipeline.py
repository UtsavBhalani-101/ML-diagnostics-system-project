import pandas as pd

from engine.Layer_2.Signals.DateTime.Phase_A.phase_a_pipeline import run_datetime_phase_a
from engine.Layer_2.Signals.DateTime.Phase_B.phase_b_pipeline import run_datetime_phase_b


def _collect_severities(obj):
    severities = []

    if isinstance(obj, dict):
        if "severity" in obj:
            severities.append(obj["severity"])
        for value in obj.values():
            severities.extend(_collect_severities(value))
    elif isinstance(obj, list):
        for item in obj:
            severities.extend(_collect_severities(item))

    return severities


def _compute_status(payload) -> str:
    severities = _collect_severities(payload)
    if any(sev in {"CRITICAL", "ERROR"} for sev in severities):
        return "CRITICAL"
    if "WARNING" in severities:
        return "WARNING"
    return "SAFE"


def run_datetime_master_pipeline(df: pd.DataFrame, target_col: str):
    datetime_cols = df.select_dtypes(include=["datetime64[ns]", "datetime64[ns, UTC]", "datetimetz"]).columns.tolist()

    results = {
        "overall_status": "SAFE",
        "phase_a": {},
        "phase_b": {
            "feature_target": []
        }
    }

    if not datetime_cols:
        return results

    phase_a = run_datetime_phase_a(df, datetime_cols)
    phase_b = run_datetime_phase_b(df, datetime_cols, target_col)

    results["phase_a"] = phase_a
    results["phase_b"] = phase_b
    results["overall_status"] = _compute_status([phase_a, phase_b])

    return results
