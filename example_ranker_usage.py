from src.clause_ranker import rank_clauses


def main():
    for kpi in ["COI", "SDI", "CFA", "DF"]:
        result = rank_clauses(kpi)
        ranked = result.get("ranked", [])
        print(f"\nTop 5 clauses impacting {kpi}:")
        for row in ranked[:5]:
            print(f"  {row['id']}  score={row['score']:.3f}  frictions={row.get('frictions', [])}")


if __name__ == "__main__":
    main()

