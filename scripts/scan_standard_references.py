"""
Script to scan all contract JSON files for standard-form references (AIA, FIDIC, ConsensusDocs, etc.)

Outputs CSV-style data for creating a reference table in the paper.
"""

import json
import re
from pathlib import Path

# Path to the processed contracts directory
BASE_DIR = Path(__file__).resolve().parent.parent / "data" / "contracts" / "processed"

# Map contract filenames to a nice label and expected standard (for the table)
CONTRACTS = {
    "UF-638_SHCC_CM_signed_contract_clauses.json": {
        "label": "UF-638_SHCC_CM",
        "role": "Construction Manager"
    },
    "UF-642_GC_Executed-1_clauses.json": {
        "label": "UF-642_GC_Executed-1",
        "role": "General Contractor"
    },
    "UF-638_SHCC_AE_signed_contract-1_clauses.json": {
        "label": "UF-638_SHCC_AE",
        "role": "Architect/Engineer"
    },
    "UF-638_SHCC_Cx_signed_contract-1_clauses.json": {
        "label": "UF-638_SHCC_Cx",
        "role": "Commissioning"
    },
    "UF-373_Collection_DB_Services-2_clauses.json": {
        "label": "UF-373_DB",
        "role": "Design-Build"
    },
}

# Patterns to detect standards
STANDARD_PATTERNS = {
    "AIA A201": r"\bAIA\b.*\bA201\b|\bDocument\s+A201\b|\bA201-?\d{4}\b",
    "AIA A101": r"\bAIA\b.*\bA101\b|\bDocument\s+A101\b|\bA101-?\d{4}\b",
    "AIA A133": r"\bAIA\b.*\bA133\b|\bDocument\s+A133\b|\bA133-?\d{4}\b",
    "AIA A141": r"\bAIA\b.*\bA141\b|\bDocument\s+A141\b|\bA141-?\d{4}\b",
    "AIA B101": r"\bAIA\b.*\bB101\b|\bDocument\s+B101\b|\bB101-?\d{4}\b",
    "AIA C203": r"\bAIA\b.*\bC203\b|\bDocument\s+C203\b|\bC203-?\d{4}\b",
    "AIA (generic)": r"\bAIA\s+Document\b|\bAIA\s+Standard\b",
    "ConsensusDocs": r"\bConsensusDocs\b|\bConsensus Docs\b|\bConsensus\s+Docs\b",
    "FIDIC": r"\bFIDIC\b",
    "UF General Conditions": r"\bUniversity of Florida\b.*General Conditions|\bUF\s+General\s+Conditions\b",
    "General Conditions (generic)": r"\bGeneral\s+Conditions\b|\bGeneral\s+Terms\s+and\s+Conditions\b",
    "Standard Form Reference": r"\bstandard\s+form\b|\bstandard\s+contract\b|\bincorporated\s+by\s+reference\b|\bForms\s+and\s+Standards\b"
}

def find_text_field(clause_obj):
    """Try to guess which field contains the main clause text."""
    for key in ["text", "clause_text", "content", "raw_text"]:
        if key in clause_obj and isinstance(clause_obj[key], str):
            return clause_obj[key]
    # Fallback: join all string fields
    strings = [str(v) for v in clause_obj.values() if isinstance(v, str)]
    return " ".join(strings)

results = []

print("Scanning contracts for standard references...\n")

for filename, info in CONTRACTS.items():
    path = BASE_DIR / filename
    if not path.exists():
        print(f"WARNING: {path} not found, skipping.")
        continue

    print(f"Processing {filename}...")
    
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    # Handle both direct clause arrays and wrapped structures
    clauses = data if isinstance(data, list) else data.get("clauses", [])
    
    if not clauses:
        print(f"  WARNING: No clauses found in {filename}")
        continue
    
    for clause in clauses:
        text = find_text_field(clause)
        if not text:
            continue
            
        lower = text.lower()
        hits = []
        
        for std_name, pattern in STANDARD_PATTERNS.items():
            if re.search(pattern, text, flags=re.IGNORECASE):
                hits.append(std_name)
        
        if hits:
            clause_id = (
                clause.get("id") or 
                clause.get("local_id") or 
                clause.get("number") or 
                clause.get("clause_id") or 
                "N/A"
            )
            
            snippet = text.strip().replace("\n", " ").replace("\r", " ")
            # Clean up multiple spaces
            snippet = re.sub(r'\s+', ' ', snippet)
            if len(snippet) > 250:
                snippet = snippet[:247] + "..."
            
            results.append({
                "contract": info["label"],
                "role": info["role"],
                "clause_id": str(clause_id),
                "standards_detected": list(set(hits)),
                "snippet": snippet
            })

print(f"\nFound {len(results)} clauses with standard references.\n")

# Print as CSV header
print("=" * 80)
print("CSV OUTPUT (copy this into Excel/Sheets):")
print("=" * 80)
print("contract,role,clause_id,standards_detected,snippet")

for r in results:
    # Escape quotes in snippet for CSV
    snippet_escaped = r['snippet'].replace('"', '""')
    standards_str = '|'.join(r['standards_detected'])
    print(
        f'"{r["contract"]}","{r["role"]}","{r["clause_id"]}",'
        f'"{standards_str}","{snippet_escaped}"'
    )

# Also print a summary
print("\n" + "=" * 80)
print("SUMMARY BY CONTRACT:")
print("=" * 80)

from collections import defaultdict
by_contract = defaultdict(list)
for r in results:
    by_contract[r["contract"]].append(r)

for contract, clauses in sorted(by_contract.items()):
    print(f"\n{contract} ({len(clauses)} clauses with standard references):")
    for clause in clauses[:3]:  # Show first 3
        print(f"  - Clause {clause['clause_id']}: {', '.join(clause['standards_detected'])}")
    if len(clauses) > 3:
        print(f"  ... and {len(clauses) - 3} more")

print("\n" + "=" * 80)
print("SUMMARY BY STANDARD:")
print("=" * 80)

from collections import Counter
all_standards = []
for r in results:
    all_standards.extend(r['standards_detected'])

standard_counts = Counter(all_standards)
for std, count in standard_counts.most_common():
    print(f"  {std}: {count} references")






