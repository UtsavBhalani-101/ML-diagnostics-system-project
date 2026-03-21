import pandas as pd


def time_target_dependency_test(df: pd.DataFrame, datetime_cols: list, target_col: str):
    """
    Detects strong dependence between time progression and the target.
    """
    if target_col not in df.columns:
        return []

    findings = []
    target = pd.to_numeric(df[target_col], errors="coerce")

    if target.isna().all():
        return findings

    for col in datetime_cols:
        if col == target_col:
            continue

        pair_df = pd.DataFrame({
            "time_value": pd.to_datetime(df[col], errors="coerce"),
            "target_value": target
        }).dropna()

        if len(pair_df) < 20:
            continue

        time_numeric = pair_df["time_value"].astype("int64")
        corr = abs(time_numeric.corr(pair_df["target_value"]))

        if pd.isna(corr):
            continue

        if corr >= 0.95:
            findings.append({
                "columns": [col, target_col],
                "severity": "CRITICAL",
                "message": "Near-deterministic time-target dependency detected",
                "metrics": {
                    "time_target_correlation": round(float(corr), 4)
                },
                "flags": ["potential_temporal_leakage"]
            })
        elif corr >= 0.8:
            findings.append({
                "columns": [col, target_col],
                "severity": "WARNING",
                "message": "Strong time-target dependency detected",
                "metrics": {
                    "time_target_correlation": round(float(corr), 4)
                },
                "flags": ["temporal_dependency"]
            })

    return findings
