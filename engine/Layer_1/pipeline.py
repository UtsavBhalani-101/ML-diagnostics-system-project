import pandas as pd
import numpy as np
import traceback
from dataclasses import asdict
from engine.Layer_1 import signals
from engine.Layer_1 import logic
from engine.Layer_1.formatter import format_final_output
from Backend.file_support_check import load_dataframe_from_file


def convert_numpy_types(obj):
    """
    Recursively convert numpy types to Python native types for JSON serialization.
    """
    if isinstance(obj, np.integer):
        return int(obj)
    elif isinstance(obj, np.floating):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, dict):
        return {k: convert_numpy_types(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [convert_numpy_types(item) for item in obj]
    elif isinstance(obj, tuple):
        return tuple(convert_numpy_types(item) for item in obj)
    else:
        return obj


def run_pipeline(file_path: str) -> dict:
    """
    Run the full Layer 1 diagnostic pipeline.

    Layer 1 always analyzes the ENTIRE DataFrame (all columns).

    Args:
        file_path: Path to the dataset file

    Returns:
        Dictionary with pipeline results (JSON-serializable), containing:
            - data_loaded (bool)
            - shape (list[int])
            - signals (dict)
            - logic (list of test result dicts)
            - final_output (dict)
            - status (str)
    """
    results = {}

    try:
        # 1. Load the data
        df = load_dataframe_from_file(file_path)
        results["data_loaded"] = True
        results["shape"] = list(df.shape)

        # 2. Signal Extraction
        signal_output = signals.run_signal_extraction(df)
        results["signals"] = signal_output

        # 3. Logic Analysis — returns list[TestResult]
        test_results = logic.run_logic_extraction(signal_output)

        # Serialize dataclasses to plain dicts
        results["logic"] = [asdict(r) for r in test_results]

        # Convert any remaining numpy types
        results = convert_numpy_types(results)

        # 4. Format final output for frontend
        results["final_output"] = format_final_output(results)

        results["status"] = "success"
        return results

    except Exception as e:
        traceback.print_exc()
        return {
            "data_loaded": False,
            "shape": [0, 0],
            "signals": {},
            "logic": [],
            "final_output": {},
            "status": "error",
            "message": str(e),
        }


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        result = run_pipeline(sys.argv[1])
        print(f"\nPipeline status: {result.get('status')}")
        for test in result.get("logic", []):
            print(f"  [{test['status']}] {test['test']}: {test['message']}")
    else:
        print("Usage: python pipeline.py <path_to_csv>")