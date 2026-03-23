"""
Layer 5 — Conditional Modeling Pipeline (Orchestrator)
======================================================
Detects whether the task is classification or regression, then
delegates to the appropriate dedicated pipeline module.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from engine.Layer_5.classification_pipeline import run_classification_modeling
from engine.Layer_5.regression_pipeline import run_regression_modeling
from engine.Layer_5.shared import _coerce_features, _detect_task


def run_conditional_modeling(
    df: pd.DataFrame,
    target_column: str,
    decision: str,
) -> dict[str, Any]:
    """
    Public entry point for Layer 5.

    1. Handle BLOCK decision early.
    2. Detect task type (classification vs regression).
    3. Delegate to the matching pipeline.
    """
    normalized_decision = str(decision).upper().strip()

    # ── blocked by Layer 4 ──────────────────────────────────────────────
    if normalized_decision == "BLOCK":
        return {
            "task": None,
            "status": "BLOCK",
            "warning": "Data not suitable for modeling",
            "models": [],
            "best_model": None,
            "best_model_valid": False,
            "visualization": None,
            "insight": "Diagnostics blocked modelling, so no benchmark models were executed.",
            "baseline_rmse": None,
            "target_std": None,
        }

    # ── validate target column ──────────────────────────────────────────
    if target_column not in df.columns:
        raise ValueError(f"Target column '{target_column}' not found in dataset.")

    working_df = df.dropna(subset=[target_column])
    if working_df.empty:
        raise ValueError("Target column contains only missing values after filtering.")

    y = working_df[target_column]

    # ── detect task and delegate ────────────────────────────────────────
    task = _detect_task(y)

    if task == "classification":
        return run_classification_modeling(df, target_column, decision)
    else:
        return run_regression_modeling(df, target_column, decision)
