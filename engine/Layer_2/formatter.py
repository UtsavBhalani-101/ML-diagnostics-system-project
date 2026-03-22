"""
Layer 2 Output Formatter
=======================
Builds a compact, frontend-friendly summary from feature-level diagnostics.
"""

from engine.severity_aggregation import (
    compute_column_based_score,
    compute_layer2_overall_score,
)


def _flatten_phase_a(group_name: str, phase_a: dict) -> list[dict]:
    findings = []

    for column_name, tests in phase_a.items():
        for test_name, test_data in tests.items():
            findings.append({
                "scope": "phase_a",
                "group": group_name,
                "column": column_name,
                "test": test_name,
                "severity": test_data.get("severity", "SAFE"),
                "message": test_data.get("message", ""),
                "metrics": test_data.get("metrics", {}),
                "flags": test_data.get("flags", []),
            })

    return findings


def _flatten_phase_b(phase_b: dict) -> list[dict]:
    findings = []

    for section_name, items in phase_b.items():
        for item in items:
            findings.append({
                "scope": "phase_b",
                "group": section_name,
                "columns": item.get("columns", []),
                "severity": item.get("severity", "SAFE"),
                "message": item.get("message", ""),
                "metrics": item.get("metrics", {}),
                "flags": item.get("flags", []),
                "correlation": item.get("correlation"),
            })

    return findings


def build_layer2_summary(phase_a: dict, phase_b: dict, total_columns: int = 1) -> dict:
    findings = []
    findings.extend(_flatten_phase_a("numeric", phase_a.get("numeric", {})))
    findings.extend(_flatten_phase_a("categorical", phase_a.get("categorical", {})))
    findings.extend(_flatten_phase_b(phase_b))

    critical = [item for item in findings if item["severity"] == "CRITICAL"]
    warning = [item for item in findings if item["severity"] == "WARNING"]
    safe = [item for item in findings if item["severity"] == "SAFE"]

    phase_a_findings = [f for f in findings if f["scope"] == "phase_a"]
    phase_b_findings = [f for f in findings if f["scope"] == "phase_b"]

    phase_a_score = compute_column_based_score(phase_a_findings, total_columns)
    phase_b_score = compute_column_based_score(phase_b_findings, total_columns)
    overall_score = compute_layer2_overall_score(phase_a_score, phase_b_score)

    return {
        "critical": critical,
        "warning": warning,
        "safe": safe,
        "overall_status": overall_score["status"],
        "score": overall_score["score"],
        "critical_count": overall_score["critical_count"],
        "warning_count": overall_score["warning_count"],
        "aggregation": {
            "phase_a": {
                "score": phase_a_score["score"],
                "status": phase_a_score["status"],
                "severity_score": phase_a_score["details"]["severity_score"],
                "column_impact": phase_a_score["details"]["column_impact"],
                "affected_columns": phase_a_score["details"]["affected_columns"],
            },
            "phase_b": {
                "score": phase_b_score["score"],
                "status": phase_b_score["status"],
                "severity_score": phase_b_score["details"]["severity_score"],
                "column_impact": phase_b_score["details"]["column_impact"],
                "affected_columns": phase_b_score["details"]["affected_columns"],
            },
            "combined_score": overall_score["score"],
            "phase_a_contribution": overall_score["phase_a_contribution"],
            "phase_b_contribution": overall_score["phase_b_contribution"],
        },
    }
