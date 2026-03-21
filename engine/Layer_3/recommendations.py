from typing import Any


def _append_recommendation(
    recommendations: list[dict[str, Any]],
    issue: str,
    recommendation: str,
    severity: str,
    affected_columns: list[str] | None = None,
    confidence: str = "medium",
):
    recommendations.append({
        "issue": issue,
        "recommendation": recommendation,
        "severity": severity,
        "affected_columns": affected_columns or [],
        "confidence": confidence,
    })


def _severity_to_confidence(severity: str) -> str:
    normalized = severity.upper()
    if normalized == "CRITICAL":
        return "high"
    if normalized == "WARNING":
        return "medium"
    return "low"


def _severity_bucket(severity: str) -> str:
    normalized = severity.upper()
    if normalized == "CRITICAL":
        return "CRITICAL"
    if normalized == "WARNING":
        return "WARNING"
    return "SAFE"


def _from_layer1(layer1_report: dict[str, Any], recommendations: list[dict[str, Any]]):
    if not layer1_report:
        return

    for section_name in ("critical", "warning"):
        for risk in layer1_report.get("risks", {}).get(section_name, []):
            title = str(risk.get("check_name", "")).lower()
            message = str(risk.get("title", ""))
            columns = risk.get("columns", []) or []
            severity = _severity_bucket(str(risk.get("status", section_name)).upper())

            if "missing" in title:
                _append_recommendation(
                    recommendations,
                    issue=message,
                    recommendation="Consider imputing using mean, median, or mode, or dropping the column if missingness is too high.",
                    severity=severity,
                    affected_columns=columns,
                    confidence=_severity_to_confidence(severity),
                )
            elif "constant" in title:
                _append_recommendation(
                    recommendations,
                    issue=message,
                    recommendation="Consider dropping near-constant or constant features because they contribute little statistical signal.",
                    severity=severity,
                    affected_columns=columns,
                    confidence=_severity_to_confidence(severity),
                )
            elif "mixed" in title:
                _append_recommendation(
                    recommendations,
                    issue=message,
                    recommendation="Review and standardize the column type before modelling so coercion does not silently distort the data.",
                    severity=severity,
                    affected_columns=columns,
                    confidence=_severity_to_confidence(severity),
                )
            elif "duplicate" in title:
                _append_recommendation(
                    recommendations,
                    issue=message,
                    recommendation="Review duplicate rows and remove them if they do not represent meaningful repeated observations.",
                    severity=severity,
                    affected_columns=columns,
                    confidence=_severity_to_confidence(severity),
                )


def _from_layer2_phase_a(layer2_report: dict[str, Any], recommendations: list[dict[str, Any]]):
    phase_a = layer2_report.get("phase_a", {})

    for dtype_name, columns in phase_a.items():
        for column_name, tests in columns.items():
            for test_name, test_data in tests.items():
                severity = _severity_bucket(str(test_data.get("severity", "SAFE")))
                if severity == "SAFE":
                    continue

                test_name_lower = test_name.lower()
                message = str(test_data.get("message", test_name))

                if "missing" in test_name_lower:
                    _append_recommendation(
                        recommendations,
                        issue=message,
                        recommendation="Consider imputing the column or removing it if missingness is too high for reliable estimation.",
                        severity=severity,
                        affected_columns=[column_name],
                        confidence=_severity_to_confidence(severity),
                    )
                elif "outlier" in test_name_lower:
                    _append_recommendation(
                        recommendations,
                        issue=message,
                        recommendation="Consider capping extreme values, using a robust transformation, or validating whether the outliers are data errors.",
                        severity=severity,
                        affected_columns=[column_name],
                        confidence=_severity_to_confidence(severity),
                    )
                elif "concentration" in test_name_lower:
                    _append_recommendation(
                        recommendations,
                        issue=message,
                        recommendation="Consider dropping the feature if it is near-constant or has overwhelming value concentration.",
                        severity=severity,
                        affected_columns=[column_name],
                        confidence=_severity_to_confidence(severity),
                    )
                elif "cardinality" in test_name_lower:
                    _append_recommendation(
                        recommendations,
                        issue=message,
                        recommendation="Consider grouping infrequent labels or using an encoding strategy that can handle high-cardinality categories.",
                        severity=severity,
                        affected_columns=[column_name],
                        confidence=_severity_to_confidence(severity),
                    )
                elif "rare" in test_name_lower:
                    _append_recommendation(
                        recommendations,
                        issue=message,
                        recommendation="Consider grouping rare categories into a shared bucket before modelling to reduce fragmentation.",
                        severity=severity,
                        affected_columns=[column_name],
                        confidence=_severity_to_confidence(severity),
                    )


def _from_layer2_phase_b(layer2_report: dict[str, Any], recommendations: list[dict[str, Any]]):
    phase_b = layer2_report.get("phase_b", {})

    for item in phase_b.get("feature_feature", []):
        severity = _severity_bucket(str(item.get("severity", "SAFE")))
        if severity == "SAFE":
            continue
        _append_recommendation(
            recommendations,
            issue=str(item.get("message", "Strong feature relationship detected")),
            recommendation="Consider removing one of the correlated features or retaining only the more stable and interpretable signal.",
            severity=severity,
            affected_columns=item.get("columns", []) or [],
            confidence=_severity_to_confidence(severity),
        )

    for item in phase_b.get("feature_target", []):
        severity = _severity_bucket(str(item.get("severity", "SAFE")))
        if severity == "SAFE":
            continue
        _append_recommendation(
            recommendations,
            issue=str(item.get("message", "Strong feature-target association detected")),
            recommendation="Review the feature for potential leakage or shortcut learning before training downstream models.",
            severity=severity,
            affected_columns=item.get("columns", []) or [],
            confidence=_severity_to_confidence(severity),
        )


def generate_layer_3_recommendations(layer1_report: dict[str, Any], layer2_report: dict[str, Any]) -> dict[str, Any]:
    recommendations: list[dict[str, Any]] = []

    _from_layer1(layer1_report, recommendations)
    _from_layer2_phase_a(layer2_report, recommendations)
    _from_layer2_phase_b(layer2_report, recommendations)

    return {
        "recommendations": recommendations
    }
