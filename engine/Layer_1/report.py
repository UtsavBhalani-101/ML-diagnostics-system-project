"""
Layer 1 Report Generator
========================
Formats and prints the diagnostic results from logic.py.
"""


def print_layer1_report(result: dict) -> None:
    """
    Print a formatted Layer 1 diagnostic report.
    
    Args:
        result: Dictionary from pipeline.run_pipeline() with structure:
            - logic: [list of TestResult dicts]
            - signals: dict of signals
    """
    print("\n" + "="*60)
    print("           DATASET TRIAGE (LAYER 1)")
    print("="*60)
    
    # ============================================================
    # Section 1: Key Facts
    # ============================================================
    signals = result.get("signals", {})
    
    # Dimensions
    print("\n[DIMENSIONS]")
    print("-" * 40)
    
    rows = signals.get('rows', 'N/A')
    rows_str = f"{rows:,}" if isinstance(rows, (int, float)) else str(rows)
    print(f"  Rows:        {rows_str}")
    
    print(f"  Columns:     {signals.get('cols', 'N/A')}")
    
    # ============================================================
    # Section 2: Diagnostic Tests
    # ============================================================
    tests = result.get("logic", [])
    
    print("\n" + "="*60)
    print("           DIAGNOSTIC TESTS")
    print("="*60)
    
    # Count statuses
    safe_count = sum(1 for t in tests if t.get("status") == "SAFE")
    warning_count = sum(1 for t in tests if t.get("status") == "WARNING")
    critical_count = sum(1 for t in tests if t.get("status") == "CRITICAL")
    total_count = len(tests)
    
    # Status symbols (ASCII safe)
    status_symbols = {"SAFE": "[OK]", "WARNING": "[!]", "CRITICAL": "[X]"}
    
    for details in tests:
        test_name = details.get("test", "unknown")
        status = details.get("status", "unknown")
        symbol = status_symbols.get(status, "[?]")
        
        print(f"\n{symbol} {test_name.replace('_', ' ').title()}")
        print(f"   Message:    {details.get('message', 'N/A')}")
        
        metrics = details.get("metrics", {})
        for metric_k, metric_v in metrics.items():
            print(f"   Metric:     {metric_k} = {metric_v}")
        
        
        # Print column info if present (for column-scoped tests)
        if "affected_columns" in details and details["affected_columns"]:
            print(f"   Columns:    {details['affected_columns']}")
    
    # ============================================================
    # Section 3: Summary
    # ============================================================
    print("\n" + "="*60)
    print("           SUMMARY")
    print("="*60)
    
    # Calculate overall health - highest risk status detected
    if critical_count > 0:
        overall_health = "CRITICAL"
    elif warning_count > 0:
        overall_health = "WARNING"
    else:
        overall_health = "SAFE"
    
    print(f"\n  Overall Health: {overall_health}")
    print(f"  Tests:          {safe_count} SAFE, {warning_count} WARNING, {critical_count} CRITICAL")
    
    print("\n" + "="*60 + "\n")


def get_report_string(result: dict) -> str:
    """
    Returns the report as a string instead of printing.
    Useful for saving to file or API responses.
    """
    import io
    from contextlib import redirect_stdout
    
    f = io.StringIO()
    with redirect_stdout(f):
        print_layer1_report(result)
    
    return f.getvalue()


if __name__ == "__main__":
    pass