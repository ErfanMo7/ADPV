"""
Unit tests for KPI improvement calculation logic.

Tests the normalization, capping, and weighting functions.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.kpi_scoring import compute_kpi_improvements, compute_overall_improvement


def test_share_conversion():
    """Test that kpi_impact_share percentages are converted to fractions correctly."""
    # Input: 0.6% should become 0.006 decimal (frontend multiplies by 100)
    kpi_impact = {"COI": 0.6, "SDI": 0.5, "CFA": 0.3, "DF": 0.2}
    severity = 1.0
    
    result = compute_kpi_improvements(kpi_impact, severity)
    
    # Expected: 0.6% * 1.0 * 1.0 = 0.006 (as decimal, frontend will multiply by 100 to show 0.6%)
    assert abs(result["COI"] - 0.006) < 0.0001, f"Expected 0.006, got {result['COI']}"
    assert abs(result["SDI"] - 0.005) < 0.0001, f"Expected 0.005, got {result['SDI']}"
    assert abs(result["CFA"] - 0.003) < 0.0001, f"Expected 0.003, got {result['CFA']}"
    assert abs(result["DF"] - 0.002) < 0.0001, f"Expected 0.002, got {result['DF']}"


def test_severity_normalization():
    """Test that severity is normalized to [0,1]."""
    kpi_impact = {"COI": 1.0, "SDI": 0.0, "CFA": 0.0, "DF": 0.0}
    
    # Test severity > 1 (should be treated as percentage)
    result1 = compute_kpi_improvements(kpi_impact, severity=50.0)
    # Expected: (1.0/100) * (50.0/100) * 1.0 = 0.005 (as decimal)
    assert abs(result1["COI"] - 0.005) < 0.0001, f"Expected ~0.005, got {result1['COI']}"
    
    # Test severity = 0.5 (already normalized)
    result2 = compute_kpi_improvements(kpi_impact, severity=0.5)
    # Expected: (1.0/100) * 0.5 * 1.0 = 0.005 (as decimal)
    assert abs(result2["COI"] - 0.005) < 0.0001, f"Expected ~0.005, got {result2['COI']}"
    
    # Test severity = 0
    result3 = compute_kpi_improvements(kpi_impact, severity=0.0)
    assert result3["COI"] == 0.0, f"Expected 0.0, got {result3['COI']}"


def test_capping_behavior():
    """Test that improvements are capped at 5% per KPI."""
    kpi_impact = {"COI": 10.0, "SDI": 0.0, "CFA": 0.0, "DF": 0.0}  # 10% impact
    severity = 1.0
    
    result = compute_kpi_improvements(kpi_impact, severity)
    
    # Expected: (10.0/100) * 1.0 * 1.0 = 0.10, but capped at 5% = 0.05 (as decimal)
    assert abs(result["COI"] - 0.05) < 0.0001, f"Expected 0.05 (capped), got {result['COI']}"
    
    # Test with even larger value
    kpi_impact2 = {"COI": 20.0, "SDI": 0.0, "CFA": 0.0, "DF": 0.0}
    result2 = compute_kpi_improvements(kpi_impact2, severity)
    assert abs(result2["COI"] - 0.05) < 0.0001, f"Expected 0.05 (capped), got {result2['COI']}"


def test_zero_severity():
    """Test that severity = 0 results in 0% improvement."""
    kpi_impact = {"COI": 5.0, "SDI": 3.0, "CFA": 2.0, "DF": 1.0}
    severity = 0.0
    
    result = compute_kpi_improvements(kpi_impact, severity)
    
    assert result["COI"] == 0.0, f"Expected 0%, got {result['COI']}%"
    assert result["SDI"] == 0.0, f"Expected 0%, got {result['SDI']}%"
    assert result["CFA"] == 0.0, f"Expected 0%, got {result['CFA']}%"
    assert result["DF"] == 0.0, f"Expected 0%, got {result['DF']}%"


def test_zero_impact_share():
    """Test that zero impact share results in 0% improvement."""
    kpi_impact = {"COI": 0.0, "SDI": 0.0, "CFA": 0.0, "DF": 0.0}
    severity = 1.0
    
    result = compute_kpi_improvements(kpi_impact, severity)
    
    assert result["COI"] == 0.0, f"Expected 0%, got {result['COI']}%"
    assert result["SDI"] == 0.0, f"Expected 0%, got {result['SDI']}%"
    assert result["CFA"] == 0.0, f"Expected 0%, got {result['CFA']}%"
    assert result["DF"] == 0.0, f"Expected 0%, got {result['DF']}%"


def test_overall_weight_sum():
    """Test that overall improvement uses correct weights."""
    # Create improvements that sum to a known value
    per_kpi = {"COI": 1.0, "SDI": 1.0, "CFA": 1.0, "DF": 1.0}
    
    overall = compute_overall_improvement(per_kpi)
    
    # Expected: 1.0 * 0.35 + 1.0 * 0.30 + 1.0 * 0.20 + 1.0 * 0.15 = 1.0
    expected = 1.0 * 0.35 + 1.0 * 0.30 + 1.0 * 0.20 + 1.0 * 0.15
    assert abs(overall - expected) < 0.01, f"Expected {expected}, got {overall}"


def test_overall_improvement_rounding():
    """Test that overall improvement is rounded to 4 decimal places."""
    per_kpi = {"COI": 0.00123456, "SDI": 0.00234567, "CFA": 0.00345678, "DF": 0.00456789}
    
    overall = compute_overall_improvement(per_kpi)
    
    # Check that it's rounded to 4 decimal places
    rounded_str = f"{overall:.4f}"
    assert float(rounded_str) == overall, f"Expected 4 decimal places, got {overall}"


def test_complete_calculation():
    """Test a complete realistic calculation."""
    kpi_impact = {"COI": 0.6, "SDI": 0.5, "CFA": 0.4, "DF": 0.3}
    severity = 0.72
    
    per_kpi = compute_kpi_improvements(kpi_impact, severity)
    
    # Expected calculations (as decimals, frontend will multiply by 100):
    # COI: (0.6/100) * 0.72 * 1.0 = 0.00432
    # SDI: (0.5/100) * 0.72 * 1.0 = 0.0036
    # CFA: (0.4/100) * 0.72 * 1.0 = 0.00288
    # DF: (0.3/100) * 0.72 * 1.0 = 0.00216
    
    assert abs(per_kpi["COI"] - 0.00432) < 0.0001, f"Expected ~0.00432, got {per_kpi['COI']}"
    assert abs(per_kpi["SDI"] - 0.0036) < 0.0001, f"Expected ~0.0036, got {per_kpi['SDI']}"
    assert abs(per_kpi["CFA"] - 0.00288) < 0.0001, f"Expected ~0.00288, got {per_kpi['CFA']}"
    assert abs(per_kpi["DF"] - 0.00216) < 0.0001, f"Expected ~0.00216, got {per_kpi['DF']}"
    
    overall = compute_overall_improvement(per_kpi)
    # Expected: 0.00432*0.35 + 0.0036*0.30 + 0.00288*0.20 + 0.00216*0.15 = 0.003492
    expected_overall = 0.00432*0.35 + 0.0036*0.30 + 0.00288*0.20 + 0.00216*0.15
    assert abs(overall - expected_overall) < 0.0001, f"Expected ~{expected_overall}, got {overall}"


if __name__ == "__main__":
    print("Running KPI scoring tests...")
    
    test_share_conversion()
    print("✓ Share conversion test passed")
    
    test_severity_normalization()
    print("✓ Severity normalization test passed")
    
    test_capping_behavior()
    print("✓ Capping behavior test passed")
    
    test_zero_severity()
    print("✓ Zero severity test passed")
    
    test_zero_impact_share()
    print("✓ Zero impact share test passed")
    
    test_overall_weight_sum()
    print("✓ Overall weight sum test passed")
    
    test_overall_improvement_rounding()
    print("✓ Overall improvement rounding test passed")
    
    test_complete_calculation()
    print("✓ Complete calculation test passed")
    
    print("\n✅ All tests passed!")

