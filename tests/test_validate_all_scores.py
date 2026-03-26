"""
Test suite for the comprehensive clause score validator.

This test ensures that all clause improvement calculations are mathematically correct.
"""

import sys
from pathlib import Path

# Add project root to path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

import subprocess
import json


def test_all_clause_scores_satisfy_invariants():
    """
    Test that all clause scores satisfy numerical invariants.
    
    This test runs the full validation script and ensures it passes.
    """
    script_path = BASE_DIR / "scripts" / "validate_all_scores.py"
    
    # Run the validation script
    result = subprocess.run(
        [sys.executable, str(script_path)],
        capture_output=True,
        text=True,
        cwd=str(BASE_DIR)
    )
    
    # Print output for debugging
    print("Validation script output:")
    print(result.stdout)
    if result.stderr:
        print("Validation script errors:")
        print(result.stderr)
    
    # Check that validation passed
    assert "Validation PASSED" in result.stdout or "Validation passed" in result.stdout, \
        f"Validation failed. Output: {result.stdout}\nErrors: {result.stderr}"
    
    # Also check the summary file
    summary_path = BASE_DIR / "results" / "validation_summary.json"
    if summary_path.exists():
        with summary_path.open("r") as f:
            summary = json.load(f)
        assert summary["validation_passed"], \
            f"Validation summary indicates failure: {summary}"
        assert summary["total_errors"] == 0, \
            f"Found {summary['total_errors']} validation errors"


if __name__ == "__main__":
    test_all_clause_scores_satisfy_invariants()
    print("✅ All validation tests passed!")





