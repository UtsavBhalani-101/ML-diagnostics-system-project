from __future__ import annotations

from typing import Any


SEVERITY_RANK = {
    "CRITICAL": 3,
    "WARNING": 2,
    "SAFE": 1,
}


def _top_layer1_points(layer1: dict[str, Any]) -> list[str]:
    final_output = layer1.get("final_output", layer1 or {})
    risks = final_output.get("risks", {})
    points: list[str] = []

    for severity_key in ("critical", "warning"):
        for risk in risks.get(severity_key, []) or []:
            title = str(risk.get("title", "")).strip()
            status = str(risk.get("status", severity_key)).upper()
            if title:
                points.append(f"Layer 1 {status}: {title}")

    return points


def _top_layer2_points(layer2: dict[str, Any]) -> list[str]:
    summary = layer2.get("summary", {})
    findings = []
    findings.extend(summary.get("critical", []) or [])
    findings.extend(summary.get("warning", []) or [])

    findings.sort(
        key=lambda item: (
            -SEVERITY_RANK.get(str(item.get("severity", "SAFE")).upper(), 0),
            str(item.get("message", "")),
        )
    )

    points: list[str] = []
    for item in findings:
        severity = str(item.get("severity", "SAFE")).upper()
        message = str(item.get("message", "")).strip()
        columns = item.get("columns") or ([item["column"]] if item.get("column") else [])
        if not message:
            continue
        if columns:
            points.append(f"Layer 2 {severity}: {message} ({', '.join(columns)})")
        else:
            points.append(f"Layer 2 {severity}: {message}")

    return points


def _has_strong_feature_target_association(layer2: dict[str, Any]) -> bool:
    for finding in (layer2.get("phase_b", {}) or {}).get("feature_target", []) or []:
        severity = str(finding.get("severity", "SAFE")).upper()
        flags = {str(flag).lower() for flag in (finding.get("flags", []) or [])}
        metrics = finding.get("metrics", {}) or {}

        if severity in {"CRITICAL", "WARNING"} and (
            "potential_leakage" in flags
            or "potential_target_leakage" in flags
            or "dominant_feature" in flags
            or "dominant_categorical_signal" in flags
        ):
            return True

        for value in metrics.values():
            try:
                if float(value) >= 0.8:
                    return True
            except (TypeError, ValueError):
                continue

    return False


def _layer2_warning_count(layer2: dict[str, Any]) -> int:
    summary = layer2.get("summary", {}) or {}
    return len(summary.get("critical", []) or []) + len(summary.get("warning", []) or [])


def _confidence(
    final_decision: str,
    layer1_status: str,
    many_layer2_warnings: bool,
    strong_feature_target_association: bool,
    reasoning_count: int,
    has_layer3: bool,
) -> str:
    supporting_signals = 0

    if final_decision == "BLOCK" and layer1_status == "CRITICAL":
        supporting_signals += 1
    if final_decision == "WARNING" and strong_feature_target_association:
        supporting_signals += 1
    if final_decision == "WARNING" and many_layer2_warnings:
        supporting_signals += 1
    if final_decision == "PROCEED" and layer1_status != "CRITICAL" and not strong_feature_target_association and not many_layer2_warnings:
        supporting_signals += 2
    if reasoning_count >= 2:
        supporting_signals += 1
    if has_layer3:
        supporting_signals += 1

    if reasoning_count == 0:
        return "low"
    if supporting_signals >= 3:
        return "high"
    if supporting_signals >= 2:
        return "medium"
    return "low"


def generate_layer_4_decision(layer1: dict[str, Any], layer2: dict[str, Any], layer3: dict[str, Any]) -> dict[str, Any]:
    layer1_final = layer1.get("final_output", layer1 or {})
    layer1_status = str(layer1_final.get("overall_status", "SAFE")).upper()
    strong_feature_target_association = _has_strong_feature_target_association(layer2 or {})
    many_layer2_warnings = _layer2_warning_count(layer2 or {}) >= 3

    if layer1_status == "CRITICAL":
        final_decision = "BLOCK"
    elif strong_feature_target_association or many_layer2_warnings:
        final_decision = "WARNING"
    else:
        final_decision = "PROCEED"

    reasoning = []
    reasoning.extend(_top_layer1_points(layer1 or {}))
    reasoning.extend(_top_layer2_points(layer2 or {}))

    if final_decision == "WARNING" and strong_feature_target_association:
        reasoning.insert(0, "Layer 2 indicates strong feature-target association, which may reflect leakage risk.")
    elif final_decision == "WARNING" and many_layer2_warnings:
        reasoning.insert(0, "Layer 2 produced multiple non-safe findings, so the dataset needs caution before modelling.")
    elif final_decision == "PROCEED":
        reasoning.insert(0, "No blocking structural failures or major feature-target risk signals were detected.")
    elif final_decision == "BLOCK":
        reasoning.insert(0, "Layer 1 found critical structural issues that block reliable downstream modelling.")

    reasoning = list(dict.fromkeys(point for point in reasoning if point.strip()))[:5]

    confidence = _confidence(
        final_decision=final_decision,
        layer1_status=layer1_status,
        many_layer2_warnings=many_layer2_warnings,
        strong_feature_target_association=strong_feature_target_association,
        reasoning_count=len(reasoning),
        has_layer3=bool((layer3 or {}).get("recommendations")),
    )

    return {
        "final_decision": final_decision,
        "confidence": confidence,
        "reasoning": reasoning,
    }
