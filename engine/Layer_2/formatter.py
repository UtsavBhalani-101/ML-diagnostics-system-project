"""
Layer 2 Output Formatter
========================
Builds a compact, frontend-friendly summary from feature-level diagnostics.
"""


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


def build_layer2_summary(phase_a: dict, phase_b: dict) -> dict:
    findings = []
    findings.extend(_flatten_phase_a("numeric", phase_a.get("numeric", {})))
    findings.extend(_flatten_phase_a("categorical", phase_a.get("categorical", {})))
    findings.extend(_flatten_phase_b(phase_b))

    critical = [item for item in findings if item["severity"] == "CRITICAL"]
    warning = [item for item in findings if item["severity"] == "WARNING"]
    safe = [item for item in findings if item["severity"] == "SAFE"]

    return {
        "critical": critical,
        "warning": warning,
        "safe": safe,
    }
