from __future__ import annotations

from math import sqrt
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, GradientBoostingRegressor, RandomForestClassifier, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor


def _detect_problem_type(target: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(target) or pd.api.types.is_object_dtype(target) or pd.api.types.is_categorical_dtype(target):
        return "classification"

    unique_count = target.nunique(dropna=True)
    unique_ratio = unique_count / max(len(target), 1)
    if pd.api.types.is_integer_dtype(target) and unique_count <= 20 and unique_ratio <= 0.2:
        return "classification"

    return "regression"


def _coerce_features(df: pd.DataFrame) -> pd.DataFrame:
    features = df.copy()
    for column in features.columns:
        if pd.api.types.is_datetime64_any_dtype(features[column]):
            features[column] = features[column].astype("int64").astype("float64")
    return features


def _build_preprocessor(X: pd.DataFrame) -> ColumnTransformer:
    numeric_columns = X.select_dtypes(include=[np.number, "bool"]).columns.tolist()
    categorical_columns = [column for column in X.columns if column not in numeric_columns]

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


def _split_data(X: pd.DataFrame, y: pd.Series, problem_type: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    stratify = y if problem_type == "classification" and y.nunique(dropna=True) > 1 else None
    return train_test_split(X, y, test_size=0.2, random_state=42, stratify=stratify)


def _insight(status: str, warning: str | None, problem_type: str, results: list[dict[str, Any]]) -> str:
    if status == "BLOCK":
        return "Diagnostics blocked modelling, so no benchmark models were executed."

    if not results:
        return "Baseline models could not be evaluated on the current dataset."

    if problem_type == "classification":
        best = max(results, key=lambda item: item["metrics"].get("f1_score", float("-inf")))
        metric_text = f"best weighted F1 = {best['metrics'].get('f1_score')}"
    else:
        best = max(results, key=lambda item: item["metrics"].get("r2", float("-inf")))
        metric_text = f"best R2 = {best['metrics'].get('r2')}"

    prefix = "Proceed with caution. " if warning else ""
    return f"{prefix}{best['model'].title()} performed best in this quick baseline benchmark ({metric_text})."


def run_conditional_modeling(df: pd.DataFrame, target_column: str, decision: str) -> dict[str, Any]:
    normalized_decision = str(decision).upper().strip()
    if normalized_decision == "BLOCK":
        return {
            "status": "BLOCK",
            "warning": "Data not suitable for modeling",
            "problem_type": None,
            "model_results": [],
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

    problem_type = _detect_problem_type(y)
    models = _classification_models() if problem_type == "classification" else _regression_models()
    preprocessor = _build_preprocessor(X)
    X_train, X_test, y_train, y_test = _split_data(X, y, problem_type)

    model_results: list[dict[str, Any]] = []
    for model_name, estimator in models:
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
            if problem_type == "classification"
            else _regression_metrics(y_test, predictions)
        )
        model_results.append(
            {
                "model": model_name,
                "metrics": metrics,
            }
        )

    warning = None
    if normalized_decision == "WARNING":
        warning = "Layer 4 flagged caution. Baseline models were run, but results should be interpreted carefully."

    return {
        "status": normalized_decision,
        "warning": warning,
        "problem_type": problem_type,
        "model_results": model_results,
        "insight": _insight(normalized_decision, warning, problem_type, model_results),
    }
