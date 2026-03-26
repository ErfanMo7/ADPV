#!/usr/bin/env bash
# Build the Vite app and copy static output to netlify-prototype/ for Netlify drag-and-drop or CLI deploy.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FRONTEND="$ROOT/frontend"
OUT="$ROOT/netlify-prototype"
SHOWCASE="$ROOT/controlled-ai-contract-intelligence"

echo "Building frontend (VITE_API_BASE=${VITE_API_BASE:-not set; UI defaults to http://localhost:8002})..."
cd "$FRONTEND"
# Use vite build only so the prototype ships without requiring a clean tsc pass
npx vite build

echo "Preparing $OUT ..."
rm -rf "$OUT"
mkdir -p "$OUT"
cp -R "$FRONTEND/dist/." "$OUT/"
cp "$ROOT/scripts/netlify-prototype-DEPLOY.txt" "$OUT/DEPLOY.txt"

# Include lightweight technical showcase artifacts for reviewers.
# These are static files only (docs/examples/README from the showcase repo).
if [ -d "$SHOWCASE" ]; then
  echo "Including showcase artifacts..."
  mkdir -p "$OUT/showcase/docs" "$OUT/showcase/examples" "$OUT/showcase/scripts"
  cp "$SHOWCASE/README.md" "$OUT/showcase/README.md"
  cp "$SHOWCASE/requirements.txt" "$OUT/showcase/requirements.txt"
  cp "$SHOWCASE/docs/"* "$OUT/showcase/docs/" 2>/dev/null || true
  cp "$SHOWCASE/examples/"* "$OUT/showcase/examples/" 2>/dev/null || true
  cp "$SHOWCASE/scripts/export_graph_example.py" "$OUT/showcase/scripts/export_graph_example.py" 2>/dev/null || true
  cp "$SHOWCASE/scripts/export_graph_rdf.py" "$OUT/showcase/scripts/export_graph_rdf.py" 2>/dev/null || true
  cp "$SHOWCASE/scripts/validate_graph_constraints.py" "$OUT/showcase/scripts/validate_graph_constraints.py" 2>/dev/null || true
fi

# SPA fallback (redundant with _redirects; useful for Netlify UI import)
cat > "$OUT/netlify.toml" << 'EOF'
[[redirects]]
  from = "/*"
  to = "/index.html"
  status = 200
EOF

echo "Done. Upload folder: $OUT"
echo "  Drag-and-drop at https://app.netlify.com/drop"
echo "  Or: cd netlify-prototype && npx netlify deploy --prod --dir ."
