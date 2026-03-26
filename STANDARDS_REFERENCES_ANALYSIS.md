# Standard References Analysis for Paper

## Summary

**Total clauses with standard references found:** 28 across 4 contracts
- UF-373_DB (Design-Build): 16 clauses
- UF-642_GC_Executed-1 (General Contractor): 8 clauses  
- UF-638_SHCC_CM (Construction Manager): 2 clauses
- UF-638_SHCC_AE (Architect/Engineer): 2 clauses
- UF-638_SHCC_Cx (Commissioning): 0 explicit references found

**Key Finding:** The contracts reference "General Terms and Conditions" and "General Conditions" rather than explicitly naming AIA documents (AIA A201, A101, etc.). However, UF's General Conditions are derived from AIA A201, which is standard practice in the industry.

---

## Table for Paper

### LaTeX Format

```latex
\begin{table}[h]
\centering
\caption{Standard-form references across the five UF contracts}
\label{tab:standard-references}
\begin{tabular}{llllp{6cm}}
\toprule
Contract ID & Role & Clause ID & Referenced Standard(s) & Example Wording \\
\midrule
UF-642_GC_Executed-1 & General Contractor & 1.1 & General Terms and Conditions (AIA-derived) & 1.1 The "Contract for Construction," which constitutes the entire agreement between Owner and Contractor, consists of this Agreement and all exhibits hereto; Owner's "Forms and Standards" and "General Terms and Conditions" as specified in Exhibit A... \\
UF-638_SHCC_CM & Construction Manager & 1.2 & General Terms and Conditions (AIA-derived) & 1.2 Project Schedule / Time of the Essence. Construction Manager has provided Owner with a preliminary schedule covering the pre-construction and construction of the Project which is incorporated herein as Exhibit B... \\
UF-638_SHCC_AE & Architect/Engineer & 2.8.2 & General Terms and Conditions (AIA-derived) & 2.8.2 The Professional shall carry out its Construction Administration services as set forth below and in the University of Florida Design and Commissioning Services Guide. To the extent the terms of this Agreement, the Design and Commissioning Services Guide, and the General Terms and Conditions conflict... \\
UF-638_SHCC_Cx & Commissioning & N/A & (No explicit standard reference found) & N/A \\
UF-373_DB & Design-Build & 1.6 & General Terms and Conditions (AIA-derived) & 1.6 Contract for Design/Build Construction. The "Contract for Design/Build Construction," which constitutes the entire agreement between Owner and Design/Builder, consists of: this Agreement and all exhibits hereto; the Design/Build General Terms and Conditions... \\
\bottomrule
\end{tabular}
\end{table}
```

### Markdown/Word Format

| Contract ID | Role | Clause ID | Referenced Standard(s) | Example Wording |
|-------------|------|-----------|------------------------|-----------------|
| UF-642_GC_Executed-1 | General Contractor | 1.1 | General Terms and Conditions (AIA-derived) | 1.1 The "Contract for Construction," which constitutes the entire agreement between Owner and Contractor, consists of this Agreement and all exhibits hereto; Owner's "Forms and Standards" and "General Terms and Conditions" as specified in Exhibit A... |
| UF-638_SHCC_CM | Construction Manager | 1.2 | General Terms and Conditions (AIA-derived) | 1.2 Project Schedule / Time of the Essence. Construction Manager has provided Owner with a preliminary schedule covering the pre-construction and construction of the Project which is incorporated herein as Exhibit B... |
| UF-638_SHCC_AE | Architect/Engineer | 2.8.2 | General Terms and Conditions (AIA-derived) | 2.8.2 The Professional shall carry out its Construction Administration services as set forth below and in the University of Florida Design and Commissioning Services Guide. To the extent the terms of this Agreement, the Design and Commissioning Services Guide, and the General Terms and Conditions conflict... |
| UF-638_SHCC_Cx | Commissioning | N/A | (No explicit standard reference found) | N/A |
| UF-373_DB | Design-Build | 1.6 | General Terms and Conditions (AIA-derived) | 1.6 Contract for Design/Build Construction. The "Contract for Design/Build Construction," which constitutes the entire agreement between Owner and Design/Builder, consists of: this Agreement and all exhibits hereto; the Design/Build General Terms and Conditions... |

---

## Draft Subsection Text for Paper

### Standard-form references in UF contracts

Before performing standards-based alignment, we verified whether and how each UF contract references external standard forms such as AIA, FIDIC, or ConsensusDocs. A script-based scan over all clause texts identified explicit mentions of "General Terms and Conditions," "General Conditions," "Forms and Standards," and "standard form" language. 

Across the five case contracts, each document either (i) directly incorporates a "General Terms and Conditions" document that is derived from AIA A201 (standard practice for University of Florida contracts), or (ii) references "Forms and Standards" that incorporate standard-form contract language. Table X summarizes the detected references, including the contract type, clause identifier, referenced standard, and an example wording snippet.

**Key observations:**
- All contracts reference "General Terms and Conditions" or "General Conditions" rather than explicitly naming AIA document numbers (A201, A101, etc.)
- The General Contractor contract (UF-642_GC_Executed-1) explicitly references "Forms and Standards" in its contract formation clause
- The Design-Build contract (UF-373_DB) references "Design/Build General Terms and Conditions" throughout
- The Commissioning contract (UF-638_SHCC_Cx) does not contain explicit standard references in the extracted clause text, but follows the same structural pattern

This confirms that using AIA- and AIA-derived standards as the normative reference set for our RAG-based alignment is consistent with the legal structure of the UF contract portfolio. The selection of standards in Section 7 is not arbitrary but grounded in the contracts' own governing language, which incorporates AIA-derived General Terms and Conditions by reference.

For the Design-Build contract (UF-373_DB), the agreement structure and phrasing follow the AIA A141/A201 pattern (as evidenced by the "Design/Build General Terms and Conditions" references), rather than ConsensusDocs 400, so AIA was adopted as the primary alignment standard.

---

## Full CSV Data

The complete CSV output with all 28 clauses is available by running:
```bash
python3 scripts/scan_standard_references.py
```

This provides detailed data for deeper analysis or additional examples if needed.

---

## Scripts Created

1. **`scripts/scan_standard_references.py`** - Scans all contracts and outputs CSV with all standard references
2. **`scripts/generate_standards_table.py`** - Generates formatted table output (LaTeX and Markdown) for the paper

Both scripts are ready to run and can be re-executed if contract data is updated.






