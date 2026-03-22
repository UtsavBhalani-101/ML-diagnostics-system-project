"""
Severity Aggregation Module
===========================
Provides weighted severity scoring to replace worst-case logic.
"""

SEVERITY_WEIGHTS = {
    "CRITICAL": 3,
    "WARNING": 2,
    "SAFE": 0,
}


def compute_test_based_score(tests: list[dict], total_columns: int = 1) -> dict:
    """
    Layer 1 style: Test-based aggregation.
    
    Args:
        tests: List of test result dicts with 'status' key
        total_columns: Total number of columns in dataset
    
    Returns:
        dict with score, status, critical_count, warning_count, details
    """
    if not tests:
        return {
            "score": 0.0,
            "status": "SAFE",
            "critical_count": 0,
            "warning_count": 0,
            "safe_count": 0,
            "total_tests": 0,
            "details": {
                "severity_score": 0.0,
                "column_impact": 0.0,
            }
        }
    
    total_tests = len(tests)
    
    critical_count = sum(1 for t in tests if t.get("status") == "CRITICAL")
    warning_count = sum(1 for t in tests if t.get("status") == "WARNING")
    safe_count = sum(1 for t in tests if t.get("status") == "SAFE")
    
    severity_score = sum(SEVERITY_WEIGHTS.get(t.get("status", "SAFE"), 0) for t in tests) / total_tests
    
    affected_columns = set()
    for t in tests:
        if t.get("affected_columns"):
            affected_columns.update(t["affected_columns"])
    column_impact = len(affected_columns) / max(total_columns, 1)
    
    overall_score = (0.7 * severity_score) + (0.3 * column_impact)
    
    if overall_score >= 2.2:
        status = "CRITICAL"
    elif overall_score >= 1.2:
        status = "WARNING"
    else:
        status = "SAFE"
    
    return {
        "score": round(overall_score, 3),
        "status": status,
        "critical_count": critical_count,
        "warning_count": warning_count,
        "safe_count": safe_count,
        "total_tests": total_tests,
        "details": {
            "severity_score": round(severity_score, 3),
            "severity_weighted_sum": sum(SEVERITY_WEIGHTS.get(t.get("status", "SAFE"), 0) for t in tests),
            "column_impact": round(column_impact, 3),
            "affected_column_count": len(affected_columns),
        }
    }


def compute_column_based_score(findings: list[dict], total_columns: int) -> dict:
    """
    Layer 2 style: Column-based aggregation.
    
    Args:
        findings: Flat list of findings from layer 2
        total_columns: Total number of feature columns
    
    Returns:
        dict with score, status, critical_count, warning_count, details
    """
    if not findings:
        return {
            "score": 0.0,
            "status": "SAFE",
            "critical_count": 0,
            "warning_count": 0,
            "safe_count": 0,
            "total_findings": 0,
            "details": {
                "severity_score": 0.0,
                "column_impact": 0.0,
                "affected_columns": [],
            }
        }
    
    critical_findings = [f for f in findings if f.get("severity") == "CRITICAL"]
    warning_findings = [f for f in findings if f.get("severity") == "WARNING"]
    safe_findings = [f for f in findings if f.get("severity") == "SAFE"]
    
    critical_count = len(critical_findings)
    warning_count = len(warning_findings)
    safe_count = len(safe_findings)
    total_findings = len(findings)
    
    severity_score = sum(SEVERITY_WEIGHTS.get(f.get("severity", "SAFE"), 0) for f in findings) / total_findings
    
    affected_columns = set()
    for f in findings:
        cols = f.get("columns", [])
        if isinstance(cols, list):
            affected_columns.update(cols)
        elif f.get("column"):
            affected_columns.add(f["column"])
    
    column_impact = len(affected_columns) / max(total_columns, 1)
    
    overall_score = (0.7 * severity_score) + (0.3 * column_impact)
    
    if overall_score >= 2.2:
        status = "CRITICAL"
    elif overall_score >= 1.2:
        status = "WARNING"
    else:
        status = "SAFE"
    
    return {
        "score": round(overall_score, 3),
        "status": status,
        "critical_count": critical_count,
        "warning_count": warning_count,
        "safe_count": safe_count,
        "total_findings": total_findings,
        "details": {
            "severity_score": round(severity_score, 3),
            "severity_weighted_sum": sum(SEVERITY_WEIGHTS.get(f.get("severity", "SAFE"), 0) for f in findings),
            "column_impact": round(column_impact, 3),
            "affected_column_count": len(affected_columns),
            "affected_columns": sorted(affected_columns),
        }
    }


def compute_layer2_overall_score(phase_a_score: dict, phase_b_score: dict) -> dict:
    """
    Combine Phase A and Phase B scores for Layer 2 overall status.
    Phase B (feature relationships) has higher weight since it affects model quality.
    """
    phase_a_weight = 0.4
    phase_b_weight = 0.6
    
    combined_score = (
        phase_a_score["score"] * phase_a_weight +
        phase_b_score["score"] * phase_b_weight
    )
    
    total_critical = phase_a_score["critical_count"] + phase_b_score["critical_count"]
    total_warning = phase_a_score["warning_count"] + phase_b_score["warning_count"]
    
    if combined_score >= 2.2:
        status = "CRITICAL"
    elif combined_score >= 1.2:
        status = "WARNING"
    else:
        status = "SAFE"
    
    return {
        "score": round(combined_score, 3),
        "status": status,
        "critical_count": total_critical,
        "warning_count": total_warning,
        "phase_a_contribution": round(phase_a_score["score"] * phase_a_weight, 3),
        "phase_b_contribution": round(phase_b_score["score"] * phase_b_weight, 3),
    }
