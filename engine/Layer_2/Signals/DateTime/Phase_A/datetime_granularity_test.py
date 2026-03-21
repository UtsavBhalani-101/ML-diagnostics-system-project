import pandas as pd


def datetime_granularity_test(series: pd.Series):
    """
    Estimates the effective granularity of a datetime column.
    """
    clean = pd.to_datetime(series, errors="coerce").dropna().sort_values()

    if len(clean) < 3:
        return {
            "severity": "SAFE",
            "message": "Insufficient variation"
        }

    diffs = clean.diff().dropna()
    positive_diffs = diffs[diffs > pd.Timedelta(0)]

    if positive_diffs.empty:
        return {
            "severity": "WARNING",
            "message": "Datetime granularity could not be inferred",
            "flags": ["repeated_timestamps"]
        }

    min_diff = positive_diffs.min()

    if min_diff >= pd.Timedelta(days=365):
        granularity = "yearly"
    elif min_diff >= pd.Timedelta(days=28):
        granularity = "monthly"
    elif min_diff >= pd.Timedelta(days=1):
        granularity = "daily"
    elif min_diff >= pd.Timedelta(hours=1):
        granularity = "hourly"
    elif min_diff >= pd.Timedelta(minutes=1):
        granularity = "minutely"
    else:
        granularity = "sub-minute"

    return {
        "severity": "SAFE",
        "message": "Datetime granularity diagnostics",
        "metrics": {
            "minimum_step_seconds": round(float(min_diff.total_seconds()), 4),
            "granularity": granularity
        },
        "flags": []
    }
