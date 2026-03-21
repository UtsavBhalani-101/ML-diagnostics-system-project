import pandas as pd
import sys
import os

# Add the project root to sys.path so we can import engine modules
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "../../../../"))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from engine.Layer_2.dtype_schema import infer_dtype_candidates
from engine.Layer_2.apply_normalization import apply_dtype_normalization
from engine.Layer_2.Signals.Numeric.Phase_A.phase_a_pipeline import run_numeric_phase_a
from engine.Layer_2.Signals.Numeric.Phase_B.phase_b_pipeline import run_phase_b


def _collect_severities(obj):
    severities = []

    if isinstance(obj, dict):
        if "severity" in obj:
            severities.append(obj["severity"])
        for value in obj.values():
            severities.extend(_collect_severities(value))
    elif isinstance(obj, list):
        for item in obj:
            severities.extend(_collect_severities(item))

    return severities


def _compute_status(payload) -> str:
    severities = _collect_severities(payload)
    if any(sev in {"CRITICAL", "ERROR"} for sev in severities):
        return "CRITICAL"
    if "WARNING" in severities:
        return "WARNING"
    return "SAFE"


def run_numeric_master_pipeline(df: pd.DataFrame, target_col: str):
    """
    Master pipeline for Layer 2 Numeric Processing.
    1. Infer dtype plan
    2. Apply normalization
    3. Run Phase A on normalized numeric columns
    4. Run Phase B on normalized numeric columns
    """
    results = {
        "overall_status": "SAFE",
        "normalization_plan": {},
        "normalization_report": {},
        "phase_a": {},
        "phase_b": {
            "feature_feature": [],
            "feature_target": []
        }
    }

    # Step 1: Infer Plan
    plan = infer_dtype_candidates(df)
    results["normalization_plan"] = plan

    # Step 2: Apply Normalization
    normalized_df, norm_report = apply_dtype_normalization(df, plan)
    results["normalization_report"] = norm_report

    # Step 3: Identify Numeric Columns
    numeric_cols = normalized_df.select_dtypes(include=["number"]).columns.tolist()

    if not numeric_cols:
        return results

    # Step 4: Run Phase A 
    phase_a_results = run_numeric_phase_a(normalized_df, numeric_cols)
    results["phase_a"] = phase_a_results

    # Step 5: Run Phase B
    # Note: Target column might have been dropped or renamed, but we assume it exists.
    if target_col in normalized_df.columns:
        phase_b_results = run_phase_b(normalized_df, target_col)
        results["phase_b"] = phase_b_results
    else:
        results["phase_b"] = {
            "feature_feature": [],
            "feature_target": [{
                "severity": "ERROR",
                "message": f"Target column '{target_col}' not found after normalization."
            }]
        }

    results["overall_status"] = _compute_status([results["phase_a"], results["phase_b"]])

    return results


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python numeric_master_pipeline.py <dataset.csv> <target_column>")
        sys.exit(1)

    file_path = sys.argv[1]
    target_column = sys.argv[2]
    
    print(f"Loading {file_path}...")
    df = pd.read_csv(file_path)

    print("Running Numeric Master Pipeline...")
    results = run_numeric_master_pipeline(df, target_column)
    
    import json
    print("\n--- NORMALIZATION REPORT ---")
    print(json.dumps(results["normalization_report"], indent=2))
    
    print("\n--- PHASE A RESULTS ---")
    print(json.dumps(results["phase_a"], indent=2))
    
    print("\n--- PHASE B RESULTS ---")
    print(json.dumps(results["phase_b"], indent=2))
