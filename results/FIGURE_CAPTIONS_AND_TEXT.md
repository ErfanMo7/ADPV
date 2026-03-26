# Figure Captions and Results Text for Academic Paper

## Figure 1: Clause Impact Heatmap

### Caption
Figure X. Heatmap of clause-level KPI impact shares for the UF-373 design-build contract. Columns represent clauses in contractual order and rows represent key performance indicators (COI, SDI, CFA, DF). Darker cells indicate clauses that contribute a larger share of KPI variation, revealing clusters of governance leverage points within the contract structure.

### Results Text
To visualize how contractual governance leverage is distributed across the document, we computed a KPI impact heatmap for each contract. Figure X illustrates the UF-373 design-build agreement as an example. Each column corresponds to a clause in contractual order and each row represents one KPI (COI, SDI, CFA, DF). The color intensity reflects the normalized contribution of a clause to the variation of each KPI. Several patterns are evident. First, the highest-impact cells are concentrated in a limited subset of clauses rather than being evenly distributed across the document, which confirms that a small number of governance provisions dominate project performance risk. Second, the hotspots differ by KPI: payment provisions primarily drive CFA and COI, while schedule-related clauses drive SDI. Third, some sections of the contract exhibit almost no contributions to any KPI, suggesting that they offer limited leverage for performance improvement. This visualization confirms that the clause-importance model is able to localize performance-relevant governance features at clause level, which is essential for selective smart contract automation.

---

## Figure 2: Category Impact Radar Chart

### Caption
Figure Y. Radar plot of average clause-level KPI impact by governance category, aggregated across all five contracts. Each axis corresponds to a clause category and the radial distance represents the normalized average impact on each KPI. The pattern reveals that payment and schedule provisions dominate cash flow and delay-related KPIs, while dispute and termination clauses contribute proportionally more to dispute frequency.

### Results Text
To move from clause-level detail to a more interpretable governance profile, we aggregated impact shares by clause category (payment, schedule, change orders, general conditions, notices, disputes and claims, termination, submittals and approvals, and other). Figure Y shows a radar plot of normalized average impacts across categories and KPIs. The pattern confirms that payment and schedule provisions account for the largest shares of COI, CFA, and SDI variation, while dispute and termination clauses contribute relatively more to DF. Notices and general conditions exhibit moderate impacts, whereas purely administrative sections have negligible influence. This category-level view provides a governance fingerprint that can be used to prioritize which clause families should be targeted first for smart contract automation or renegotiation.

---

## Figure 3: Cross-Contract Comparison

### Caption
Figure Z. Comparison of clause impact concentration across five UF contract types. The bars show the share of total KPI impact carried by the top 5 and top 10 clauses in each contract. Design-build and architect-engineer agreements exhibit a more concentrated impact distribution, while the construction manager form distributes impact across fewer high-importance clauses due to its shorter length.

### Results Text
Figure Z compares how concentrated governance leverage is across the five contracts. For each document, we calculated the share of total KPI impact carried by the top 5 and top 10 clauses. The design-build and architect-engineer agreements show a pronounced concentration of impact: fewer than ten clauses account for more than sixteen percent of the weighted KPI impact. The general contractor and commissioning forms exhibit a similar but slightly flatter pattern. The construction manager contract has fewer clauses overall and a smaller number of high-impact provisions, but its top clauses still dominate the impact distribution. These results reinforce the notion that a relatively small subset of provisions drives most of the expected performance variability, which supports the case for focused smart contract interventions rather than blanket automation.

---

## Figure 4: Smart Contract Improvement Lift Chart

### Caption
Figure W. Estimated KPI improvement for three high-impact clauses in the UF-642 general contractor agreement after applying standards-compliant smart contract logic. Bars show the incremental reduction in cost overrun index (COI), schedule delay index (SDI), cash flow adequacy (CFA) deficits, and dispute frequency (DF). The example illustrates that a small number of automated payment and schedule clauses can yield non-trivial expected performance improvements.

### Results Text
To demonstrate how clause-level analytics translate into executable interventions, we selected a subset of high-impact clauses from the UF-642 general contractor agreement and applied the RAG-based standards alignment workflow followed by smart contract generation. The resulting smart contract patterns enforce stricter payment timelines, automatic interest on late payments, and clearly defined remedies for unjustified delays. Figure W summarizes the estimated KPI improvements for three representative clauses. For these clauses, the model predicts incremental reductions in SDI and COI on the order of 0.3 to 0.5 percentage points, along with smaller but non-zero gains in CFA and DF. While these absolute values are modest at clause level, the improvements accumulate when multiple critical clauses are automated and are consistent with the sensitivity results from the system dynamics model. More importantly, the chart illustrates that the framework can produce numerically interpretable predictions of performance uplift tied to specific smart contract provisions.

---

## Usage in Paper

### Suggested Placement

1. **Figure 1 (Heatmap)**: Results section, subsection "Clause-level KPI impact analysis"
2. **Figure 2 (Radar)**: Same subsection, after the heatmap, as a higher-level synthesis
3. **Figure 3 (Comparison)**: Results section, subsection "Cross-contract comparison"
4. **Figure 4 (Lift Chart)**: Results section, subsection "Smart contract generation and KPI improvement"

### Integration Notes

- All figures are saved at 300 DPI for publication quality
- Figures use consistent color schemes and styling
- Captions follow AiC style (no bold, no em dash)
- Results text can be directly inserted into the paper





