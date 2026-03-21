"""
Layer 1 Output Formatter
=========================
Transforms raw pipeline output into a clean, frontend-ready JSON structure.

Final output structure:
    - overall_status: highest severity across all tests
    - summary: test count breakdown
    - key_facts: size
    - risks: critical (CRITICAL) and warning tests, ranked
    - no_issues: all SAFE tests
"""


# Human-readable titles for each check_id
CHECK_TITLES = {
    "dataset_size": "Dataset Size Adequacy",
    "global_missing": "Global Missing Values",
    "column_missing": "Column Missing Values",
    "duplicates": "Duplicate Rows",
    "constant_columns": "Constant Features",
    "mixed_columns": "Mixed Data Types",
    "hidden_missing": "Hidden Missing Values",
}


def _format_test(test_data: dict) -> dict:
    """
    Format a single test result into a frontend-friendly dict.
    """
    check_id = test_data.get("test", "unknown")
    entry = {
        "id": check_id,
        "title": test_data.get("message"),
        "check_name": CHECK_TITLES.get(check_id, check_id.replace("_", " ").title()),
        "metric": test_data.get("metrics"),
        "status": test_data.get("status"),
    }

    # Include optional fields only if present
    if test_data.get("affected_columns"):
        entry["columns"] = test_data["affected_columns"]

    return entry


def format_final_output(raw_pipeline: dict) -> dict:
    """
    Transform raw pipeline output into the final frontend-ready structure.

    Args:
        raw_pipeline: Dictionary from run_pipeline() with keys:
            data_loaded, shape, signals, logic, status

    Returns:
        Frontend-ready dictionary with:
            overall_status, summary, key_facts, risks, no_issues
    """
    tests = raw_pipeline.get("logic", [])
    signals = raw_pipeline.get("signals", {})

    # --- Overall Status ---
    statuses = [t.get("status") for t in tests]
    critical_count = statuses.count("CRITICAL")
    warning_count = statuses.count("WARNING")
    safe_count = statuses.count("SAFE")

    if critical_count > 0:
        overall_status = "CRITICAL"
    elif warning_count > 0:
        overall_status = "WARNING"
    else:
        overall_status = "HEALTHY"

    # --- Key Facts ---
    key_facts = {
        "size": {
            "rows": signals.get("rows"),
            "columns": signals.get("cols"),
            "shape": f"{signals.get('rows')} x {signals.get('cols')}",
        }
    }

    # --- Categorize Tests ---
    critical = []
    warnings = []
    no_issues = []

    for test_data in tests:
        entry = _format_test(test_data)
        status = test_data.get("status")

        if status == "CRITICAL":
            critical.append(entry)
        elif status == "WARNING":
            warnings.append(entry)
        else:
            no_issues.append(entry)

    # --- Build Final Output ---
    return {
        "overall_status": overall_status,
        "summary": {
            "total_tests": len(tests),
            "critical": critical_count,
            "warning": warning_count,
            "safe": safe_count,
        },
        "key_facts": key_facts,
        "risks": {
            "critical": critical,
            "warning": warnings,
        },
        "no_issues": no_issues,
    }
