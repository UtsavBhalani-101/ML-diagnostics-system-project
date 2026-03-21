import pandas as pd

def apply_dtype_normalization(
    df: pd.DataFrame,
    plan: dict,
):
    df = df.copy()

    report = {
        "converted_to_numeric": [],
        "converted_to_datetime": [],
        "converted_to_category": [],
        "flagged_mixed_numeric": [],
        "skipped": [],
    }

    df = df.convert_dtypes()

    for col, decision in plan.items():
        action = decision["action"]

        if action == "convert_to_numeric":
            converted = pd.to_numeric(df[col], errors="coerce")
            df[col] = converted.convert_dtypes()
            report["converted_to_numeric"].append(col)

        elif action == "convert_to_datetime":
            df[col] = pd.to_datetime(df[col], errors="coerce")
            report["converted_to_datetime"].append(col)

        elif action == "flag_mixed_numeric":
            # keep as object but track it
            report["flagged_mixed_numeric"].append(col)

        elif action == "convert_to_category":
            df[col] = df[col].astype("category")
            report["converted_to_category"].append(col)

        else:
            report["skipped"].append(col)

    return df, report
