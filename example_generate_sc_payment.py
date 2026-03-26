"""
Example script demonstrating full smart contract generation chain for payment clauses.

Pipeline: rank → extract → map_standard → build_sc_params → generate_sc
"""

from pathlib import Path
import json

from src.clause_ranker import rank_clauses
from src.orchestrator import create_chroma_orchestrator_with_standards_and_templates
from src.utils import extracted_to_sc_params

BASE_DIR = Path(__file__).resolve().parent
PROCESSED_DIR = BASE_DIR / "data" / "contracts" / "processed"
CLAUSES_PATH = PROCESSED_DIR / "clauses_with_kpis.json"


def load_clause_texts():
    """
    Load full clause texts from clauses_with_kpis.json.
    
    Returns:
        Dictionary mapping clause ID to clause dictionary
    """
    if not CLAUSES_PATH.exists():
        print(f"Clauses file not found: {CLAUSES_PATH}")
        return {}
    
    with CLAUSES_PATH.open("r", encoding="utf-8") as f:
        data = json.load(f)
    
    clauses = {c["id"]: c for c in data.get("clauses", [])}
    return clauses


def main():
    """
    Main workflow:
    1. Rank clauses for COI
    2. Filter to payment-related clauses
    3. For top 1-2 payment clauses:
       - Extract structured data
       - Map to standard
       - Build SC parameters
       - Generate smart contract
    4. Print structured report
    """
    # 1) Rank clauses for COI
    print("Ranking clauses for COI...")
    rankings = rank_clauses("COI")
    ranked = rankings.get("ranked", [])
    
    if not ranked:
        print("No ranked clauses found. Did you run src/clause_ranker.py?")
        return
    
    # 2) Filter to payment-related clauses
    print("Filtering for payment-related clauses...")
    payment_clauses = []
    for row in ranked:
        # Check if primary_category is Payment or Payment Friction is in frictions
        primary_category = row.get("primary_category", "")
        frictions = row.get("frictions", [])
        
        if primary_category == "Payment" or "Payment Friction" in frictions:
            payment_clauses.append(row)
    
    if not payment_clauses:
        print("No payment-related clauses found in top COI rankings.")
        return
    
    # Take top 1-2 payment clauses
    top_payment_clauses = payment_clauses[:2]
    print(f"Selected {len(top_payment_clauses)} payment clause(s) for SC generation\n")
    
    # 3) Load full clause texts
    print(f"Loading clause texts from {CLAUSES_PATH}...")
    clauses_by_id = load_clause_texts()
    
    if not clauses_by_id:
        print("No clauses loaded.")
        return
    
    # 4) Create orchestrator with all three collections
    print("Creating orchestrator with standards and templates support...")
    orchestrator = create_chroma_orchestrator_with_standards_and_templates()
    
    print("\n" + "=" * 80)
    print("Payment Smart Contract Generation Report")
    print("=" * 80 + "\n")
    
    for i, row in enumerate(top_payment_clauses, 1):
        cid = row["id"]
        score = row["score"]
        clause = clauses_by_id.get(cid)
        
        if not clause:
            print(f"Clause {cid} not found in clauses_with_kpis.json, skipping...")
            continue
        
        text = clause.get("text", "")
        section = clause.get("section_path", [])
        section_str = " > ".join(section) if section else "N/A"
        
        print("=" * 80)
        print(f"Clause {i}: {cid}   KPI=COI score={score:.3f}")
        print(f"Section: {section_str}")
        print(f"Text (truncated): {text[:200]}...")
        print()
        
        # Step 1: Extract structured data
        print("Step 1: Extracting structured data...")
        try:
            extract_result = orchestrator.run_task(
                "extract",
                "payment",
                {"raw_text": text}
            )
            
            if "error" in extract_result:
                print(f"  ❌ Extraction failed: {extract_result.get('error')}")
                print()
                continue
            
            print(f"  ✓ Extraction successful")
            
        except Exception as e:
            print(f"  ❌ Extraction error: {e}")
            print()
            continue
        
        # Step 2: Map to standard
        print("Step 2: Mapping to standard clause...")
        try:
            mapping_result = orchestrator.run_task(
                "map_standard",
                "payment",
                {"extracted_clause": extract_result}
            )
            
            if "error" in mapping_result:
                print(f"  ❌ Mapping failed: {mapping_result.get('error')}")
                print()
                continue
            
            print(f"  ✓ Mapping successful")
            matched_standard = mapping_result.get("matched_standard_id", "N/A")
            confidence = mapping_result.get("confidence")
            print(f"    Matched standard: {matched_standard}")
            if confidence is not None:
                print(f"    Confidence: {confidence:.3f}")
            
        except Exception as e:
            print(f"  ❌ Mapping error: {e}")
            print()
            continue
        
        # Step 3: Build SC parameters
        print("Step 3: Building smart contract parameters...")
        try:
            sc_params = extracted_to_sc_params(extract_result, mapping_result)
            print(f"  ✓ SC parameters built")
            print(f"    Payment schedule entries: {len(sc_params.get('payment_schedule', []))}")
            print(f"    Late fee rate (bps): {sc_params.get('late_fee_rate_bps', 'N/A')}")
            
        except Exception as e:
            print(f"  ❌ SC parameter building error: {e}")
            print()
            continue
        
        # Step 4: Generate smart contract
        print("Step 4: Generating smart contract...")
        try:
            sc_result = orchestrator.run_task(
                "generate_sc",
                "payment",
                {"sc_params": sc_params}
            )
            
            if "error" in sc_result:
                print(f"  ❌ SC generation failed: {sc_result.get('error')}")
                print()
                continue
            
            print(f"  ✓ Smart contract generated")
            print()
            
        except Exception as e:
            print(f"  ❌ SC generation error: {e}")
            print()
            continue
        
        # Print structured report
        print("-" * 80)
        print("Generated Smart Contract Summary:")
        print("-" * 80)
        
        # Key functions
        key_functions = sc_result.get("key_functions", [])
        if key_functions:
            print(f"Key Functions: {', '.join(key_functions)}")
        else:
            print("Key Functions: (not specified)")
        
        # Assumptions
        assumptions = sc_result.get("assumptions", [])
        if assumptions:
            print(f"Assumptions:")
            for assumption in assumptions:
                print(f"  - {assumption}")
        else:
            print("Assumptions: (none listed)")
        
        # Explanation (truncated)
        explanation = sc_result.get("explanation", "")
        if explanation:
            print(f"\nExplanation (truncated):")
            print(f"  {explanation[:500]}...")
        
        # Contract code (first ~40 lines)
        contract_code = sc_result.get("contract_code", "")
        if contract_code:
            print(f"\nContract Code (first ~40 lines):")
            lines = contract_code.split("\n")
            for line in lines[:40]:
                print(f"  {line}")
            if len(lines) > 40:
                print(f"  ... ({len(lines) - 40} more lines)")
        else:
            print("\nContract Code: (not generated)")
        
        print()
        print("=" * 80)
        print()


if __name__ == "__main__":
    main()








