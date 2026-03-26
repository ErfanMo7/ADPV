"""
Sync script to copy backend JSON files to frontend for consumption.

Run this after generating standards_mappings.json:
    python3 src/batch_standard_mapper.py --kpi COI
    python3 scripts/sync_standards_to_web.py
"""

from __future__ import annotations

from pathlib import Path
import json
import shutil

BASE_DIR = Path(__file__).resolve().parent.parent

BACKEND_PATH = BASE_DIR / "data" / "contracts" / "processed" / "standards_mappings.json"
FRONTEND_DATA_DIR = BASE_DIR / "frontend" / "src" / "data"
FRONTEND_STD_MAPPINGS = FRONTEND_DATA_DIR / "standardsMappings.json"
FRONTEND_STD_CLAUSES = FRONTEND_DATA_DIR / "standardClauses.json"


def main() -> None:
    if not BACKEND_PATH.exists():
        print(f"[sync] Backend mappings not found at {BACKEND_PATH}")
        print("[sync] Run: python3 src/batch_standard_mapper.py --kpi COI")
        return

    FRONTEND_DATA_DIR.mkdir(parents=True, exist_ok=True)

    # Copy standards_mappings.json → frontend/src/data/standardsMappings.json
    shutil.copy2(BACKEND_PATH, FRONTEND_STD_MAPPINGS)
    print(f"[sync] Copied {BACKEND_PATH} → {FRONTEND_STD_MAPPINGS}")

    # Also copy data/standards/standard_clauses.json → frontend/src/data/standardClauses.json
    src_std = BASE_DIR / "data" / "standards" / "standard_clauses.json"
    if src_std.exists():
        shutil.copy2(src_std, FRONTEND_STD_CLAUSES)
        print(f"[sync] Copied {src_std} → {FRONTEND_STD_CLAUSES}")
    else:
        print(f"[sync] WARNING: {src_std} does not exist; standard texts won't be available.")


if __name__ == "__main__":
    main()




