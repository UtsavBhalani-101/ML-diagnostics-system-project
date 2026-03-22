"""
Example: Before vs After - Severity Aggregation
================================================
Demonstrates the difference between worst-case and weighted scoring.
"""

from engine.severity_aggregation import compute_test_based_score, compute_column_based_score, compute_layer2_overall_score

print("=" * 70)
print("EXAMPLE 1: Layer 1 - Test-Based Aggregation")
print("=" * 70)

scenario_1a = {
    "description": "BEFORE: 1 CRITICAL out of 10 tests",
    "tests": [
        {"status": "CRITICAL", "affected_columns": ["col_a"]},
    ] + [{"status": "SAFE"} for _ in range(9)],
}
scenario_1a_agg = compute_test_based_score(scenario_1a["tests"], 10)

print(f"\nScenario: {scenario_1a['description']}")
print("-" * 50)
print(f"  Total tests: 10")
print(f"  CRITICAL: 1, WARNING: 0, SAFE: 9")
print(f"\n  BEFORE (worst-case):  CRITICAL")
print(f"  AFTER (weighted):     {scenario_1a_agg['status']}")
print(f"  Score: {scenario_1a_agg['score']} (severity: {scenario_1a_agg['details']['severity_score']}, col_impact: {scenario_1a_agg['details']['column_impact']})")


scenario_1b = {
    "description": "BEFORE: 5 WARNINGs out of 10 tests",
    "tests": [
        {"status": "WARNING", "affected_columns": ["col_a", "col_b"]},
        {"status": "WARNING", "affected_columns": ["col_c"]},
        {"status": "WARNING", "affected_columns": ["col_d"]},
        {"status": "WARNING", "affected_columns": ["col_e"]},
        {"status": "WARNING", "affected_columns": ["col_f"]},
    ] + [{"status": "SAFE"} for _ in range(5)],
}
scenario_1b_agg = compute_test_based_score(scenario_1b["tests"], 10)

print(f"\nScenario: {scenario_1b['description']}")
print("-" * 50)
print(f"  Total tests: 10")
print(f"  CRITICAL: 0, WARNING: 5, SAFE: 5")
print(f"\n  BEFORE (worst-case):  WARNING")
print(f"  AFTER (weighted):     {scenario_1b_agg['status']}")
print(f"  Score: {scenario_1b_agg['score']} (severity: {scenario_1b_agg['details']['severity_score']}, col_impact: {scenario_1b_agg['details']['column_impact']})")


print("\n" + "=" * 70)
print("EXAMPLE 2: Layer 2 - Column-Based Aggregation")
print("=" * 70)

scenario_2a = {
    "description": "1 CRITICAL finding, 5 columns affected out of 20",
    "findings": [
        {"severity": "CRITICAL", "columns": ["col_a", "col_b", "col_c", "col_d", "col_e"]},
    ],
}
scenario_2a_agg = compute_column_based_score(scenario_2a["findings"], 20)

print(f"\nScenario: {scenario_2a['description']}")
print("-" * 50)
print(f"  Total findings: 1")
print(f"  CRITICAL: 1, WARNING: 0, SAFE: 0")
print(f"  Affected columns: 5/20 (25%)")
print(f"\n  BEFORE (worst-case):  CRITICAL")
print(f"  AFTER (weighted):     {scenario_2a_agg['status']}")
print(f"  Score: {scenario_2a_agg['score']}")
print(f"  Details: {scenario_2a_agg['details']}")


scenario_2b = {
    "description": "20 SAFE findings, 2 WARNINGs affecting 2 columns",
    "findings": [
        {"severity": "WARNING", "columns": ["col_a"]},
        {"severity": "WARNING", "columns": ["col_b"]},
    ] + [{"severity": "SAFE"} for _ in range(20)],
}
scenario_2b_agg = compute_column_based_score(scenario_2b["findings"], 50)

print(f"\nScenario: {scenario_2b['description']}")
print("-" * 50)
print(f"  Total findings: 22")
print(f"  CRITICAL: 0, WARNING: 2, SAFE: 20")
print(f"  Affected columns: 2/50 (4%)")
print(f"\n  BEFORE (worst-case):  WARNING")
print(f"  AFTER (weighted):     {scenario_2b_agg['status']}")
print(f"  Score: {scenario_2b_agg['score']}")


print("\n" + "=" * 70)
print("EXAMPLE 3: Layer 2 Combined Score")
print("=" * 70)

phase_a_score = {"score": 1.5, "critical_count": 2, "warning_count": 3}
phase_b_score = {"score": 0.8, "critical_count": 0, "warning_count": 1}
combined = compute_layer2_overall_score(phase_a_score, phase_b_score)

print(f"\nPhase A score: {phase_a_score['score']} (critical: {phase_a_score['critical_count']}, warning: {phase_a_score['warning_count']})")
print(f"Phase B score: {phase_b_score['score']} (critical: {phase_b_score['critical_count']}, warning: {phase_b_score['warning_count']})")
print(f"\nCombined score: {combined['score']}")
print(f"  Phase A contribution (40%): {combined['phase_a_contribution']}")
print(f"  Phase B contribution (60%): {combined['phase_b_contribution']}")
print(f"Final status: {combined['status']}")


print("\n" + "=" * 70)
print("STATUS MAPPING THRESHOLDS")
print("=" * 70)
print("""
  Score >= 2.2  -> CRITICAL  (severe issues affecting many columns)
  Score >= 1.2  -> WARNING   (moderate issues)
  Score < 1.2  -> SAFE      (minimal impact)
""")

print("=" * 70)
print("FORMULA")
print("=" * 70)
print("""
  severity_score = sum(weights) / total_tests
    where: CRITICAL=3, WARNING=2, SAFE=0

  column_impact = affected_columns / total_columns

  overall_score = (0.7 * severity_score) + (0.3 * column_impact)
""")
