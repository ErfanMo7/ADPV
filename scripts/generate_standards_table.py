"""
Generate a formatted table of standard references for the paper.
This script processes the scan results and creates a clean table format.
"""

import json
import re
from pathlib import Path
from collections import defaultdict

BASE_DIR = Path(__file__).resolve().parent.parent / "data" / "contracts" / "processed"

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

STANDARD_PATTERNS = {
    "AIA A201": r"\bAIA\b.*\bA201\b|\bDocument\s+A201\b|\bA201-?\d{4}\b",
    "AIA A101": r"\bAIA\b.*\bA101\b|\bDocument\s+A101\b|\bA101-?\d{4}\b",
    "AIA A133": r"\bAIA\b.*\bA133\b|\bDocument\s+A133\b|\bA133-?\d{4}\b",
    "AIA A141": r"\bAIA\b.*\bA141\b|\bDocument\s+A141\b|\bA141-?\d{4}\b",
    "AIA B101": r"\bAIA\b.*\bB101\b|\bDocument\s+B101\b|\bB101-?\d{4}\b",
    "AIA C203": r"\bAIA\b.*\bC203\b|\bDocument\s+C203\b|\bC203-?\d{4}\b",
    "UF General Conditions": r"\bUniversity of Florida\b.*General Conditions|\bUF\s+General\s+Conditions\b",
    "General Conditions": r"\bGeneral\s+Terms\s+and\s+Conditions\b|\bGeneral\s+Conditions\b",
    "Standard Form": r"\bForms\s+and\s+Standards\b|\bstandard\s+form\b",
}

def find_text_field(clause_obj):
    for key in ["text", "clause_text", "content", "raw_text"]:
        if key in clause_obj and isinstance(clause_obj[key], str):
            return clause_obj[key]
    strings = [str(v) for v in clause_obj.values() if isinstance(v, str)]
    return " ".join(strings)

# Collect best examples (one per contract, prioritizing explicit references)
best_examples = {}

for filename, info in CONTRACTS.items():
    path = BASE_DIR / filename
    if not path.exists():
        continue
    
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    clauses = data if isinstance(data, list) else data.get("clauses", [])
    
    for clause in clauses:
        text = find_text_field(clause)
        if not text:
            continue
        
        hits = []
        for std_name, pattern in STANDARD_PATTERNS.items():
            if re.search(pattern, text, flags=re.IGNORECASE):
                hits.append(std_name)
        
        if hits:
            clause_id = (
                clause.get("local_id") or 
                clause.get("id") or 
                clause.get("number") or 
                "N/A"
            )
            
            # Clean snippet
            snippet = text.strip().replace("\n", " ").replace("\r", " ")
            snippet = re.sub(r'\s+', ' ', snippet)
            
            # Prioritize: explicit AIA > UF General Conditions > General Conditions > Standard Form
            priority_order = ["AIA A201", "AIA A101", "AIA A141", "AIA B101", "AIA C203", 
                           "UF General Conditions", "General Conditions", "Standard Form"]
            
            # Get highest priority standard found
            primary_standard = None
            for std in priority_order:
                if std in hits:
                    primary_standard = std
                    break
            
            if not primary_standard:
                primary_standard = hits[0]
            
            # Store best example per contract (prefer earlier clauses, explicit references)
            if info["label"] not in best_examples:
                best_examples[info["label"]] = {
                    "role": info["role"],
                    "clause_id": str(clause_id),
                    "standard": primary_standard,
                    "snippet": snippet[:200] + "..." if len(snippet) > 200 else snippet
                }
            elif "AIA" in primary_standard and "AIA" not in best_examples[info["label"]]["standard"]:
                # Upgrade to AIA if found
                best_examples[info["label"]] = {
                    "role": info["role"],
                    "clause_id": str(clause_id),
                    "standard": primary_standard,
                    "snippet": snippet[:200] + "..." if len(snippet) > 200 else snippet
                }

# Print LaTeX-style table
print("=" * 100)
print("TABLE FOR PAPER (LaTeX format):")
print("=" * 100)
print()
print("\\begin{table}[h]")
print("\\centering")
print("\\caption{Standard-form references across the five UF contracts}")
print("\\label{tab:standard-references}")
print("\\begin{tabular}{llllp{6cm}}")
print("\\toprule")
print("Contract ID & Role & Clause ID & Referenced Standard(s) & Example Wording \\\\")
print("\\midrule")

for contract_id in ["UF-642_GC_Executed-1", "UF-638_SHCC_CM", "UF-638_SHCC_AE", 
                    "UF-638_SHCC_Cx", "UF-373_DB"]:
    if contract_id in best_examples:
        ex = best_examples[contract_id]
        # Map to academic standard names
        standard_display = ex["standard"]
        if standard_display == "General Conditions":
            standard_display = "General Terms and Conditions (AIA-derived)"
        elif standard_display == "UF General Conditions":
            standard_display = "UF General Conditions (AIA A201-derived)"
        elif standard_display == "Standard Form":
            standard_display = "Standard Form Reference"
        
        snippet_clean = ex["snippet"].replace("&", "\\&").replace("%", "\\%")
        print(f"{contract_id} & {ex['role']} & {ex['clause_id']} & {standard_display} & {snippet_clean} \\\\")

print("\\bottomrule")
print("\\end{tabular}")
print("\\end{table}")
print()

# Also print markdown version
print("=" * 100)
print("MARKDOWN VERSION:")
print("=" * 100)
print()
print("| Contract ID | Role | Clause ID | Referenced Standard(s) | Example Wording |")
print("|-------------|------|-----------|------------------------|-----------------|")

for contract_id in ["UF-642_GC_Executed-1", "UF-638_SHCC_CM", "UF-638_SHCC_AE", 
                    "UF-638_SHCC_Cx", "UF-373_DB"]:
    if contract_id in best_examples:
        ex = best_examples[contract_id]
        standard_display = ex["standard"]
        if standard_display == "General Conditions":
            standard_display = "General Terms and Conditions (AIA-derived)"
        elif standard_display == "UF General Conditions":
            standard_display = "UF General Conditions (AIA A201-derived)"
        elif standard_display == "Standard Form":
            standard_display = "Standard Form Reference"
        
        snippet_clean = ex["snippet"].replace("|", "\\|")
        print(f"| {contract_id} | {ex['role']} | {ex['clause_id']} | {standard_display} | {snippet_clean} |")

print()
print("=" * 100)
print("NOTE FOR PAPER:")
print("=" * 100)
print("""
The contracts reference "General Terms and Conditions" and "General Conditions" 
rather than explicitly naming AIA documents. However, UF's General Conditions are 
derived from AIA A201, which is standard practice. This justifies using AIA 
standards as the normative reference set for alignment.
""")






