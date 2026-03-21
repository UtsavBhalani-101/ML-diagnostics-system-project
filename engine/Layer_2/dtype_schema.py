import pandas as pd

def infer_dtype_candidates(
    df: pd.DataFrame,
    max_loss_ratio=0.05,
    cat_threshold=0.3,
    sparsity_threshold=0.8,
):
    """
    Observes columns and proposes dtype conversions.
    DOES NOT modify data.
    """

    total_rows = len(df)
    plan = {}

    if total_rows == 0:
        return plan

    object_cols = df.select_dtypes(include=["object", "string"]).columns

    for col in object_cols:
        col_plan = {
            "action": None,
            "reason": None,
            "details": {}
        }

        # --- sparsity check ---
        sparsity = df[col].isna().mean()
        if sparsity > sparsity_threshold:
            col_plan["action"] = "skip"
            col_plan["reason"] = "high_sparsity"
            col_plan["details"]["sparsity"] = float(sparsity)
            plan[col] = col_plan
            continue

        # --- numeric feasibility ---
        numeric_converted = pd.to_numeric(df[col], errors="coerce")
        numeric_ratio = numeric_converted.notna().mean()

        # detect mostly numeric but with corruption
        if 0.7 < numeric_ratio < 0.95:
            col_plan["action"] = "flag_mixed_numeric"
            col_plan["reason"] = "partial_numeric_conversion"
            col_plan["details"] = {
                "numeric_ratio": float(numeric_ratio)
            }
            plan[col] = col_plan
            continue

        if numeric_ratio >= (1 - max_loss_ratio):
            col_plan["action"] = "convert_to_numeric"
            col_plan["reason"] = "low_conversion_loss"
            col_plan["details"] = {
                "numeric_ratio": float(numeric_ratio)
            }
            plan[col] = col_plan
            continue

        # --- datetime feasibility ---
        datetime_converted = pd.to_datetime(df[col], errors="coerce")
        datetime_ratio = datetime_converted.notna().mean()

        if datetime_ratio > 0.9:
            col_plan["action"] = "convert_to_datetime"
            col_plan["reason"] = "high_datetime_parse_rate"
            col_plan["details"] = {
                "datetime_ratio": float(datetime_ratio)
            }
            plan[col] = col_plan
            continue

        # --- categorical feasibility ---
        n_unique = df[col].nunique(dropna=True)
        cardinality_ratio = n_unique / total_rows

        if cardinality_ratio < cat_threshold:
            col_plan["action"] = "convert_to_category"
            col_plan["reason"] = "low_cardinality"
            col_plan["details"] = {
                "cardinality_ratio": float(cardinality_ratio)
            }
            plan[col] = col_plan
            continue

        # --- fallback ---
        col_plan["action"] = "keep_object"
        col_plan["reason"] = "no_safe_conversion"
        plan[col] = col_plan

    return plan