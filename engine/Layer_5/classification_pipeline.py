"""
Layer 5 — Classification Modeling Pipeline
===========================================
Runs fast baseline classification models on the dataset and returns
structured results with metrics, best-model pick, and a confusion-matrix
visualization.  No hyperparameter tuning or cross-validation — runtime
is kept intentionally short.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.pipeline import Pipeline

from engine.Layer_5.shared import (
    SEED,
    _build_preprocessor,
    _coerce_features,
    _split_data,
)


# ── models ──────────────────────────────────────────────────────────────


def _classification_models(n_classes: int = 2) -> list[tuple[str, Any]]:
    # liblinear only supports binary classification.
    # lbfgs supports both binary and multiclass (OvR / softmax).
    solver = "liblinear" if n_classes == 2 else "lbfgs"
    return [
        ("linear", LogisticRegression(max_iter=500, solver=solver, random_state=SEED)),
        ("tree", RandomForestClassifier(n_estimators=80, max_depth=6, random_state=SEED)),
        ("boosting", GradientBoostingClassifier(random_state=SEED)),
    ]


# ── metrics ─────────────────────────────────────────────────────────────


def _classification_metrics(y_true: pd.Series, y_pred: np.ndarray) -> dict[str, float]:
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
    }


# ── visualization ───────────────────────────────────────────────────────


def _build_confusion_matrix(y_true: pd.Series, y_pred: np.ndarray) -> dict[str, Any]:
    labels = sorted(y_true.unique().tolist(), key=str)
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    return {
        "type": "confusion_matrix",
        "labels": [str(lbl) for lbl in labels],
        "matrix": cm.tolist(),
        "points": None,
    }


# ── insight ─────────────────────────────────────────────────────────────


def _generate_classification_insight(
    results: list[dict[str, Any]],
    best_model: str | None,
) -> str:
    if not results:
        return "Baseline classification models could not be evaluated on the current dataset."

    valid_models = [r for r in results if r.get("status") == "valid"]
    if not valid_models:
        return "No meaningful predictive signal detected. All classification models failed to produce useful results."

    best = next((r for r in valid_models if r["name"] == best_model), valid_models[0])

    if best_model in ("tree", "boosting"):
        return f"Non-linear patterns likely present. {best['name'].title()} performed best."

    metric_text = f"F1 = {best['metrics'].get('f1_score')}"
    return f"{best['name'].title()} performed best ({metric_text})."


# ── best-model selection ────────────────────────────────────────────────


def _pick_best_classification(results: list[dict[str, Any]]) -> tuple[str | None, bool]:
    """Pick best classification model. Returns (model_name, all_invalid)."""
    valid_models = [r for r in results if r.get("status") == "valid"]
    if not valid_models:
        return None, True
    return max(valid_models, key=lambda r: r["metrics"].get("f1_score", float("-inf")))["name"], False


# ── main entry point ───────────────────────────────────────────────────


def run_classification_modeling(
    df: pd.DataFrame,
    target_column: str,
    decision: str,
) -> dict[str, Any]:
    """Run baseline classification models and return structured results."""

    working_df = df.dropna(subset=[target_column]).copy()
    if working_df.empty:
        raise ValueError("Target column contains only missing values after filtering.")

    X = _coerce_features(working_df.drop(columns=[target_column]))
    y = working_df[target_column]

    if X.empty or X.shape[1] == 0:
        raise ValueError("No usable predictor columns are available for baseline modeling.")
    if y.nunique(dropna=True) < 2:
        raise ValueError("Target column must contain at least two distinct values for baseline modeling.")

    n_classes = int(y.nunique(dropna=True))
    model_specs = _classification_models(n_classes=n_classes)
    preprocessor = _build_preprocessor(X)
    X_train, X_test, y_train, y_test = _split_data(X, y, task="classification")

    models: list[dict[str, Any]] = []
    predictions_map: dict[str, np.ndarray] = {}

    for model_name, estimator in model_specs:
        pipeline = Pipeline(
            steps=[
                ("preprocessor", preprocessor),
                ("model", estimator),
            ]
        )
        pipeline.fit(X_train, y_train)
        predictions = pipeline.predict(X_test)

        metrics = _classification_metrics(y_test, predictions)
        model_status = "valid"

        predictions_map[model_name] = predictions
        models.append({"name": model_name, "metrics": metrics, "status": model_status})

    best_model, all_invalid = _pick_best_classification(models)

    visualization: dict[str, Any] | None = None
    if best_model and not all_invalid and best_model in predictions_map:
        visualization = _build_confusion_matrix(y_test, predictions_map[best_model])

    normalized_decision = str(decision).upper().strip()
    warning: str | None = None
    if normalized_decision == "WARNING":
        warning = "Layer 4 flagged caution. Baseline models were run, but results should be interpreted carefully."

    insight = _generate_classification_insight(models, best_model)

    return {
        "task": "classification",
        "status": normalized_decision,
        "warning": warning,
        "models": models,
        "best_model": best_model,
        "best_model_valid": not all_invalid,
        "visualization": visualization,
        "insight": insight,
        "baseline_rmse": None,
        "target_std": None,
    }
