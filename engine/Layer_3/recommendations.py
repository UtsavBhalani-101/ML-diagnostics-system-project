from __future__ import annotations

from typing import Any


def _confidence_for_severity(severity: str) -> str:
    normalized = severity.upper()
    if normalized == "CRITICAL":
        return "high"
    if normalized == "WARNING":
        return "medium"
    return "low"


def _issue_type_from_text(text: str) -> str:
    lowered = text.lower()
    if "missing" in lowered:
        return "missing_values"
    if "correlation" in lowered:
        return "high_correlation"
    if "constant" in lowered or "concentration" in lowered:
        return "near_constant"
    if "outlier" in lowered:
        return "outliers"
    if "cardinality" in lowered or "rare categor" in lowered:
        return "high_cardinality"
    if "feature-target association" in lowered or "leakage" in lowered:
        return "feature_target_leakage"
    if "mixed" in lowered:
        return "mixed_types"
    return "general_issue"


def _recommendation_for_issue(issue_type: str) -> str:
    mapping = {
        "missing_values": "Consider imputing using mean, median, or mode, or dropping the column if missingness is too high.",
        "high_correlation": "Consider removing one of the correlated features or keeping only the more stable and interpretable signal.",
        "near_constant": "Consider dropping the feature if it is near-constant or overly concentrated and adds little information.",
        "outliers": "Consider capping extreme values, applying a robust transformation, or reviewing whether the outliers are data errors.",
        "high_cardinality": "Consider grouping infrequent labels or using an encoding strategy that can handle high-cardinality categories.",
        "feature_target_leakage": "Review the feature for potential leakage or shortcut learning before training downstream models.",
        "mixed_types": "Review and standardize the column type before modelling so coercion does not silently distort the data.",
        "general_issue": "Review the diagnostic finding and apply the smallest statistically justified fix before modelling.",
    }
    return mapping[issue_type]


def _register(
    grouped: dict[tuple[str, str], dict[str, Any]],
    *,
    issue: str,
    issue_type: str,
    recommendation: str,
    severity: str,
    affected_columns: list[str] | None,
    layer: str,
    test: str,
) -> None:
    key = (issue_type, recommendation)
    entry = grouped.get(key)

    if entry is None:
        grouped[key] = {
            "issue": issue,
            "recommendation": recommendation,
            "severity": severity.upper(),
            "affected_columns": list(dict.fromkeys(affected_columns or [])),
            "confidence": _confidence_for_severity(severity),
            "source": {
                "layer": layer,
                "test": test,
            },
        }
        return

    merged_columns = entry["affected_columns"] + list(affected_columns or [])
    entry["affected_columns"] = list(dict.fromkeys(merged_columns))
    existing_severity = entry["severity"]
    severity_rank = {"CRITICAL": 3, "WARNING": 2, "SAFE": 1}
    if severity_rank.get(severity.upper(), 0) > severity_rank.get(existing_severity, 0):
        entry["severity"] = severity.upper()
        entry["confidence"] = _confidence_for_severity(severity)

    if entry["source"]["layer"] != layer or entry["source"]["test"] != test:
        existing_layer = entry["source"]["layer"]
        if existing_layer != layer:
            entry["source"]["layer"] = "Multiple Layers"
        entry["source"]["test"] = "multiple_tests"


def _ingest_layer1(layer1_report: dict[str, Any], grouped: dict[tuple[str, str], dict[str, Any]]) -> None:
    risks = layer1_report.get("risks", {})

    for severity_key in ("critical", "warning"):
        for risk in risks.get(severity_key, []):
            issue = str(risk.get("title", "")).strip()
            test = str(risk.get("id") or risk.get("check_name") or "layer1_issue")
            issue_type = _issue_type_from_text(f"{risk.get('check_name', '')} {issue}")
            recommendation = _recommendation_for_issue(issue_type)
            _register(
                grouped,
                issue=issue,
                issue_type=issue_type,
                recommendation=recommendation,
                severity=str(risk.get("status", severity_key)).upper(),
                affected_columns=list(risk.get("columns", []) or []),
                layer="Layer 1",
                test=test,
            )


def _ingest_layer2_phase_a(layer2_report: dict[str, Any], grouped: dict[tuple[str, str], dict[str, Any]]) -> None:
    phase_a = layer2_report.get("phase_a", {})

    for dtype_name, column_results in phase_a.items():
        for column_name, tests in column_results.items():
            for test_name, test_data in tests.items():
                severity = str(test_data.get("severity", "SAFE")).upper()
                if severity == "SAFE":
                    continue

                issue = str(test_data.get("message", test_name))
                issue_type = _issue_type_from_text(test_name)
                recommendation = _recommendation_for_issue(issue_type)
                _register(
                    grouped,
                    issue=issue,
                    issue_type=issue_type,
                    recommendation=recommendation,
                    severity=severity,
                    affected_columns=[column_name],
                    layer="Layer 2",
                    test=test_name,
                )


def _ingest_layer2_phase_b(layer2_report: dict[str, Any], grouped: dict[tuple[str, str], dict[str, Any]]) -> None:
    phase_b = layer2_report.get("phase_b", {})

    for section_name, findings in phase_b.items():
        for finding in findings:
            severity = str(finding.get("severity", "SAFE")).upper()
            if severity == "SAFE":
                continue

            issue = str(finding.get("message", section_name))
            issue_type = "high_correlation" if section_name == "feature_feature" else "feature_target_leakage"
            recommendation = _recommendation_for_issue(issue_type)
            _register(
                grouped,
                issue=issue,
                issue_type=issue_type,
                recommendation=recommendation,
                severity=severity,
                affected_columns=list(finding.get("columns", []) or []),
                layer="Layer 2",
                test=section_name,
            )


def generate_layer_3_recommendations(layer1_report: dict[str, Any], layer2_report: dict[str, Any]) -> dict[str, Any]:
    grouped: dict[tuple[str, str], dict[str, Any]] = {}

    _ingest_layer1(layer1_report or {}, grouped)
    _ingest_layer2_phase_a(layer2_report or {}, grouped)
    _ingest_layer2_phase_b(layer2_report or {}, grouped)

    recommendations = sorted(
        grouped.values(),
        key=lambda item: (
            {"CRITICAL": 0, "WARNING": 1, "SAFE": 2}.get(item["severity"], 3),
            item["issue"],
        ),
    )

    return {
        "recommendations": recommendations
    }
