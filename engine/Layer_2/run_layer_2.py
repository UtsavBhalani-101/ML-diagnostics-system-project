import pandas as pd

from engine.Layer_2.Signals.Numeric.Phase_A.phase_a_pipeline import run_numeric_phase_a
from engine.Layer_2.Signals.Category.Phase_A.phase_a_pipeline import run_categorical_phase_a
from engine.Layer_2.Signals.Numeric.Phase_B.phase_b_pipeline import run_phase_b
from engine.Layer_2.formatter import build_layer2_summary


def run_layer_2(df: pd.DataFrame, target_col: str) -> dict:
    """
    Minimal Layer 2 execution pipeline.

    Phase A:
    - Numeric column diagnostics
    - Categorical column diagnostics

    Phase B:
    - Numeric feature-feature correlation
    - Numeric feature-target association
    """
    if target_col not in df.columns:
        raise ValueError(f"Target column '{target_col}' not found in dataset.")

    feature_df = df.drop(columns=[target_col], errors="ignore")

    numeric_columns = feature_df.select_dtypes(include=["number"]).columns.tolist()
    categorical_columns = feature_df.select_dtypes(include=["object", "string", "category"]).columns.tolist()

    phase_a = {
        "numeric": run_numeric_phase_a(feature_df, numeric_columns) if numeric_columns else {},
        "categorical": run_categorical_phase_a(feature_df, categorical_columns) if categorical_columns else {},
    }

    phase_b = run_phase_b(df, target_col)
    if "error" in phase_b:
        raise ValueError(phase_b["error"])

    feature_columns = len(numeric_columns) + len(categorical_columns)
    summary = build_layer2_summary(phase_a, phase_b, feature_columns)

    overall_status = summary["overall_status"]
    overall_score = summary["score"]
    overall_critical_count = summary["critical_count"]
    overall_warning_count = summary["warning_count"]

    return {
        "overall_status": overall_status,
        "score": overall_score,
        "critical_count": overall_critical_count,
        "warning_count": overall_warning_count,
        "phase_a": phase_a,
        "phase_b": phase_b,
        "summary": summary,
    }
