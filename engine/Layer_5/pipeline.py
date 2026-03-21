"""
Layer 5 — Conditional Modeling Pipeline
========================================
Runs fast baseline models on the dataset and returns a structured
result with metrics, best-model pick, and a single visualization
payload (confusion matrix for classification, residual plot for
regression).  No hyperparameter tuning or cross-validation —
runtime is kept intentionally short.
"""

from __future__ import annotations

from math import sqrt
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    RandomForestClassifier,
)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_squared_error,
    r2_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeRegressor


# ── Task detection ───────────────────────────────────────────────

def _detect_task(target: pd.Series) -> str:
    """Heuristic: classify if boolean / object / categorical / low-cardinality integer."""
    if (
        pd.api.types.is_bool_dtype(target)
        or pd.api.types.is_object_dtype(target)
        or pd.api.types.is_categorical_dtype(target)
    ):
        return "classification"

    unique_count = target.nunique(dropna=True)
    unique_ratio = unique_count / max(len(target), 1)
    if pd.api.types.is_integer_dtype(target) and unique_count <= 20 and unique_ratio <= 0.2:
        return "classification"

    return "regression"


# ── Feature preprocessing ────────────────────────────────────────

def _coerce_features(df: pd.DataFrame) -> pd.DataFrame:
    features = df.copy()
    for column in features.columns:
        if pd.api.types.is_datetime64_any_dtype(features[column]):
            features[column] = features[column].astype("int64").astype("float64")
    return features


def _build_preprocessor(X: pd.DataFrame) -> ColumnTransformer:
    numeric_columns = X.select_dtypes(include=[np.number, "bool"]).columns.tolist()
    categorical_columns = [c for c in X.columns if c not in numeric_columns]

    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )

    return ColumnTransformer(
        transformers=[
            ("num", numeric_pipeline, numeric_columns),
            ("cat", categorical_pipeline, categorical_columns),
        ]
    )


# ── Model factories ──────────────────────────────────────────────

def _classification_models() -> list[tuple[str, Any]]:
    return [
        ("linear", LogisticRegression(max_iter=300, solver="liblinear", random_state=42)),
        ("tree", RandomForestClassifier(n_estimators=80, max_depth=6, random_state=42)),
        ("boosting", GradientBoostingClassifier(random_state=42)),
    ]


def _regression_models() -> list[tuple[str, Any]]:
    return [
        ("linear", LinearRegression()),
        ("tree", DecisionTreeRegressor(max_depth=6, random_state=42)),
        ("boosting", GradientBoostingRegressor(random_state=42)),
    ]


# ── Metric helpers ────────────────────────────────────────────────

def _classification_metrics(y_true: pd.Series, y_pred: np.ndarray) -> dict[str, float]:
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
    }


def _regression_metrics(y_true: pd.Series, y_pred: np.ndarray) -> dict[str, float]:
    mse = mean_squared_error(y_true, y_pred)
    return {
        "rmse": round(float(sqrt(mse)), 4),
        "r2": round(float(r2_score(y_true, y_pred)), 4),
    }


# ── Train / test split ───────────────────────────────────────────

def _split_data(
    X: pd.DataFrame,
    y: pd.Series,
    task: str,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    stratify = y if task == "classification" and y.nunique(dropna=True) > 1 else None
    return train_test_split(X, y, test_size=0.2, random_state=42, stratify=stratify)


# ── Visualization builders ───────────────────────────────────────

def _build_confusion_matrix(y_true: pd.Series, y_pred: np.ndarray) -> dict[str, Any]:
    """Return a confusion-matrix payload with string labels and a matrix of counts."""
    labels = sorted(y_true.unique().tolist(), key=str)
    cm = confusion_matrix(y_true, y_pred, labels=labels)
    return {
        "type": "confusion_matrix",
        "labels": [str(lbl) for lbl in labels],
        "matrix": cm.tolist(),
        "points": None,
    }


def _build_residual_plot(y_true: pd.Series, y_pred: np.ndarray, max_points: int = 200) -> dict[str, Any]:
    """Return a residual-plot payload (sub-sampled if the test set is large)."""
    residuals = y_true.values - y_pred
    indices = np.arange(len(y_true))
    if len(indices) > max_points:
        rng = np.random.RandomState(42)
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


# ── Insight ───────────────────────────────────────────────────────

def _insight(
    status: str,
    warning: str | None,
    task: str,
    results: list[dict[str, Any]],
    best_model: str | None,
) -> str:
    if status == "BLOCK":
        return "Diagnostics blocked modelling, so no benchmark models were executed."

    if not results:
        return "Baseline models could not be evaluated on the current dataset."

    best = next((r for r in results if r["name"] == best_model), results[0])

    if task == "classification":
        metric_text = f"best weighted F1 = {best['metrics'].get('f1_score')}"
    else:
        metric_text = f"best R² = {best['metrics'].get('r2')}"

    prefix = "Proceed with caution. " if warning else ""
    return f"{prefix}{best['name'].title()} performed best in this quick baseline benchmark ({metric_text})."


def _pick_best(task: str, results: list[dict[str, Any]]) -> str | None:
    if not results:
        return None
    if task == "classification":
        return max(results, key=lambda r: r["metrics"].get("f1_score", float("-inf")))["name"]
    return max(results, key=lambda r: r["metrics"].get("r2", float("-inf")))["name"]


# ══════════════════════════════════════════════════════════════════
#  PUBLIC API
# ══════════════════════════════════════════════════════════════════

def run_conditional_modeling(
    df: pd.DataFrame,
    target_column: str,
    decision: str,
) -> dict[str, Any]:
    """
    Run quick baseline models and return a structured result.

    Returns a dict that matches the Layer5OutputResponse schema:
        task, status, warning, models[], best_model, visualization, insight
    """
    normalized_decision = str(decision).upper().strip()

    if normalized_decision == "BLOCK":
        return {
            "task": None,
            "status": "BLOCK",
            "warning": "Data not suitable for modeling",
            "models": [],
            "best_model": None,
            "visualization": None,
            "insight": "Diagnostics blocked modelling, so no benchmark models were executed.",
        }

    if target_column not in df.columns:
        raise ValueError(f"Target column '{target_column}' not found in dataset.")

    working_df = df.dropna(subset=[target_column]).copy()
    if working_df.empty:
        raise ValueError("Target column contains only missing values after filtering.")

    X = _coerce_features(working_df.drop(columns=[target_column]))
    y = working_df[target_column]

    if X.empty or X.shape[1] == 0:
        raise ValueError("No usable predictor columns are available for baseline modeling.")
    if y.nunique(dropna=True) < 2:
        raise ValueError("Target column must contain at least two distinct values for baseline modeling.")

    task = _detect_task(y)
    model_specs = _classification_models() if task == "classification" else _regression_models()
    preprocessor = _build_preprocessor(X)
    X_train, X_test, y_train, y_test = _split_data(X, y, task)

    models: list[dict[str, Any]] = []
    best_predictions: np.ndarray | None = None
    best_score = float("-inf")

    for model_name, estimator in model_specs:
        pipeline = Pipeline(
            steps=[
                ("preprocessor", preprocessor),
                ("model", estimator),
            ]
        )
        pipeline.fit(X_train, y_train)
        predictions = pipeline.predict(X_test)

        metrics = (
            _classification_metrics(y_test, predictions)
            if task == "classification"
            else _regression_metrics(y_test, predictions)
        )

        # Track best model for visualization
        score = metrics.get("f1_score", metrics.get("r2", 0.0))
        if score is not None and score > best_score:
            best_score = score
            best_predictions = predictions

        models.append({"name": model_name, "metrics": metrics})

    best_model = _pick_best(task, models)

    # Build visualization from the best model's predictions
    visualization: dict[str, Any] | None = None
    if best_predictions is not None:
        if task == "classification":
            visualization = _build_confusion_matrix(y_test, best_predictions)
        else:
            visualization = _build_residual_plot(y_test, best_predictions)

    warning: str | None = None
    if normalized_decision == "WARNING":
        warning = "Layer 4 flagged caution. Baseline models were run, but results should be interpreted carefully."

    return {
        "task": task,
        "status": normalized_decision,
        "warning": warning,
        "models": models,
        "best_model": best_model,
        "visualization": visualization,
        "insight": _insight(normalized_decision, warning, task, models, best_model),
    }
