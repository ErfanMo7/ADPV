"""
Example script demonstrating standard clause mapping with discrepancy detection.

Uses the clause ranking system to identify top KPI-impacting clauses,
then extracts structured data and maps them to standard clauses,
highlighting differences (discrepancies).
"""

from pathlib import Path
import json

from src.clause_ranker import rank_clauses
from src.orchestrator import create_chroma_orchestrator_with_standards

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
    2. Load full clause texts
    3. Create orchestrator with standards retriever
    4. For each top clause: extract → map_standard → print discrepancies
    """
    # 1) Rank clauses for COI
    print("Ranking clauses for COI...")
    rankings = rank_clauses("COI")
    ranked = rankings.get("ranked", [])
    top_clauses = ranked[:5]  # top 5 impacting COI
    
    if not top_clauses:
        print("No ranked clauses found. Did you run src/clause_ranker.py?")
        return
    
    # 2) Load full clause texts
    print(f"Loading clause texts from {CLAUSES_PATH}...")
    clauses_by_id = load_clause_texts()
    
    if not clauses_by_id:
        print("No clauses loaded.")
        return
    
    # 3) Create orchestrator with standards retriever
    print("Creating orchestrator with standards support...")
    orchestrator = create_chroma_orchestrator_with_standards()
    
    print("\n" + "=" * 80)
    print("Top 5 COI-impacting clauses and their mapped standards:")
    print("=" * 80 + "\n")
    
    for i, row in enumerate(top_clauses, 1):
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
        print(f"Text (truncated): {text[:300]}...")
        print()
        
        # 4) Extract structured data (assume payment for this demo)
        print("Extracting structured data...")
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
        
        # 5) Map to standard using the extracted clause
        print("Mapping to standard clause...")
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
            
            print("  ✓ Mapping successful")
            print()
            
        except Exception as e:
            print(f"  ❌ Mapping error: {e}")
            print()
            continue
        
        # Print mapping results
        print("Mapped standard:")
        matched_id = mapping_result.get("matched_standard_id")
        confidence = mapping_result.get("confidence")
        rationale = mapping_result.get("mapping_rationale", "")
        
        if matched_id:
            print(f"  matched_standard_id: {matched_id}")
        else:
            print(f"  matched_standard_id: null (no good match found)")
        
        if confidence is not None:
            print(f"  confidence: {confidence:.3f}")
        else:
            print(f"  confidence: N/A")
        
        if rationale:
            print(f"  rationale: {rationale}")
        
        print("  differences:")
        diffs = mapping_result.get("differences", [])
        if isinstance(diffs, list):
            if diffs:
                for d in diffs:
                    print(f"    - {d}")
            else:
                print("    (no differences listed)")
        else:
            print(f"    {diffs}")
        
        print()
        print("-" * 80)
        print()


if __name__ == "__main__":
    main()








