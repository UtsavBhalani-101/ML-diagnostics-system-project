"""
Layer 5 — Regression Modeling Pipeline
=======================================
Runs fast baseline regression models on the dataset and returns
structured results with metrics, best-model pick, and a residual-plot
visualization.  No hyperparameter tuning or cross-validation — runtime
is kept intentionally short.

Model validity rules:
- R² >= 0 (model explains at least some variance)
- RMSE < baseline_rmse (model beats mean prediction)
"""

from __future__ import annotations

from math import sqrt  # used in _regression_metrics
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeRegressor

from engine.Layer_5.shared import (
    SEED,
    _build_preprocessor,
    _coerce_features,
    _split_data,
)


# ── models ──────────────────────────────────────────────────────────────


def _regression_models() -> list[tuple[str, Any]]:
    return [
        ("linear", LinearRegression()),
        ("tree", DecisionTreeRegressor(max_depth=6, random_state=SEED)),
        ("boosting", GradientBoostingRegressor(random_state=SEED)),
    ]


# ── baseline ────────────────────────────────────────────────────────────


def _compute_baseline_rmse(y_train: pd.Series, y_test: pd.Series) -> tuple[float, float]:
    """Compute baseline: predict mean of training target."""
    baseline_pred = np.full_like(y_test, y_train.mean(), dtype=float)
    baseline_rmse = float(np.sqrt(mean_squared_error(y_test, baseline_pred)))
    target_std = float(np.std(y_test))
    return round(baseline_rmse, 4), round(target_std, 4)


# ── metrics ─────────────────────────────────────────────────────────────


def _regression_metrics(
    y_true: pd.Series, y_pred: np.ndarray, target_std: float, baseline_rmse: float
) -> dict[str, float]:
    mse = mean_squared_error(y_true, y_pred)
    rmse = sqrt(mse)
    r2 = r2_score(y_true, y_pred)
    normalized_rmse = round(rmse / (target_std + 1e-8), 4)

    is_valid = r2 >= 0 and rmse < baseline_rmse

    return {
        "rmse": round(float(rmse), 4),
        "normalized_rmse": normalized_rmse,
        "r2": round(float(r2), 4),
        "baseline_rmse": baseline_rmse,
        "status": "valid" if is_valid else "invalid",
    }


# ── visualization ───────────────────────────────────────────────────────


def _build_residual_plot(y_true: pd.Series, y_pred: np.ndarray, max_points: int = 200) -> dict[str, Any]:
    residuals = y_true.values - y_pred
    indices = np.arange(len(y_true))
    if len(indices) > max_points:
        rng = np.random.RandomState(SEED)
        indices = rng.choice(indices, size=max_points, replace=False)
        indices.sort()

    points = [
        {
            "actual": round(float(y_true.iloc[i]), 4),
            "predicted": round(float(y_pred[i]), 4),
            "residual": round(float(residuals[i]), 4),
        }
        for i in indices
    ]
    return {
        "type": "residual_plot",
        "labels": None,
        "matrix": None,
        "points": points,
    }


# ── insight ─────────────────────────────────────────────────────────────


def _generate_regression_insight(
    results: list[dict[str, Any]],
    best_model: str | None,
    all_invalid: bool,
) -> str:
    if not results:
        return "Baseline regression models could not be evaluated on the current dataset."

    if all_invalid:
        return (
            "All models failed to outperform baseline. "
            "Dataset lacks predictive signal or contains noise."
        )

    valid_models = [r for r in results if r.get("status") == "valid"]
    if not valid_models:
        return (
            "All models failed to outperform baseline. "
            "Dataset lacks predictive signal or contains noise."
        )

    best = next((r for r in valid_models if r["name"] == best_model), valid_models[0])

    if best["name"] == "linear":
        return "Linear relationships dominate the dataset."
    elif best["name"] == "tree":
        return "Non-linear patterns are present in the data."
    else:
        return "Complex feature interactions detected."


# ── best-model selection ────────────────────────────────────────────────


def _pick_best_regression(results: list[dict[str, Any]]) -> tuple[str | None, bool]:
    """Pick best regression model by lowest RMSE among valid models. Returns (model_name, all_invalid)."""
    valid_models = [r for r in results if r.get("status") == "valid"]
    if not valid_models:
        return None, True
    return min(valid_models, key=lambda r: r["metrics"].get("rmse", float("inf")))["name"], False


# ── main entry point ───────────────────────────────────────────────────


def run_regression_modeling(
    df: pd.DataFrame,
    target_column: str,
    decision: str,
) -> dict[str, Any]:
    """Run baseline regression models and return structured results."""

    working_df = df.dropna(subset=[target_column]).copy()
    if working_df.empty:
        raise ValueError("Target column contains only missing values after filtering.")

    X = _coerce_features(working_df.drop(columns=[target_column]))
    y = working_df[target_column]

    if X.empty or X.shape[1] == 0:
        raise ValueError("No usable predictor columns are available for baseline modeling.")
    if y.nunique(dropna=True) < 2:
        raise ValueError("Target column must contain at least two distinct values for baseline modeling.")

    model_specs = _regression_models()
    preprocessor = _build_preprocessor(X)
    X_train, X_test, y_train, y_test = _split_data(X, y, task="regression")

    baseline_rmse, target_std = _compute_baseline_rmse(y_train, y_test)

    models: list[dict[str, Any]] = []
    trained_pipelines: dict[str, Pipeline] = {}

    for model_name, estimator in model_specs:
        pipeline = Pipeline(
            steps=[
                ("preprocessor", preprocessor),
                ("model", estimator),
            ]
        )
        pipeline.fit(X_train, y_train)
        predictions = pipeline.predict(X_test)

        metrics = _regression_metrics(y_test, predictions, target_std, baseline_rmse)
        model_status = metrics.get("status", "valid")

        trained_pipelines[model_name] = pipeline
        models.append({"name": model_name, "metrics": metrics, "status": model_status})

    best_model, all_invalid = _pick_best_regression(models)

    # Re-predict with the actual best model for visualization
    visualization: dict[str, Any] | None = None
    if best_model is not None and not all_invalid:
        best_predictions = trained_pipelines[best_model].predict(X_test)
        visualization = _build_residual_plot(y_test, best_predictions)

    normalized_decision = str(decision).upper().strip()
    warning: str | None = None
    if normalized_decision == "WARNING":
        warning = "Layer 4 flagged caution. Baseline models were run, but results should be interpreted carefully."
    if all_invalid:
        warning = "No models beat the baseline. The data may not contain a strong predictive signal."

    insight = _generate_regression_insight(models, best_model, all_invalid)

    return {
        "task": "regression",
        "status": normalized_decision,
        "warning": warning,
        "models": models,
        "best_model": best_model,
        "best_model_valid": not all_invalid,
        "visualization": visualization,
        "insight": insight,
        "baseline_rmse": baseline_rmse,
        "target_std": target_std,
    }
