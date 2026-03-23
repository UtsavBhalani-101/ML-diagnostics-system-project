"""
Layer 5 — Shared utilities
===========================
Common helpers used by both the classification and regression pipelines.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


SEED = 42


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


def _coerce_features(df: pd.DataFrame) -> pd.DataFrame:
    """Coerce datetime columns to numeric."""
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


def _split_data(
    X: pd.DataFrame,
    y: pd.Series,
    task: str,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    stratify = y if task == "classification" and y.nunique(dropna=True) > 1 else None
    return train_test_split(X, y, test_size=0.2, random_state=SEED, stratify=stratify)
