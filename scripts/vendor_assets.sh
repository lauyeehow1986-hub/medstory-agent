#!/usr/bin/env bash
set -euo pipefail
# Optional helper: downloads local copies of D3 v7 and Scrollama v3 into templates/assets/
# Note: MedStory v0.4 offline_mode=True already works with ZERO vendored JS using built-in
# native IntersectionObserver + pure SVG 100-person icon renderer.
DEST="mcp_server/templates/assets"
mkdir -p "$DEST"
curl -fsSL "https://cdn.jsdelivr.net/npm/d3@7/dist/d3.min.js" -o "$DEST/d3.min.js"
curl -fsSL "https://cdn.jsdelivr.net/npm/scrollama@3.2.0/build/scrollama.min.js" -o "$DEST/scrollama.min.js"
echo "Vendored d3.min.js and scrollama.min.js into $DEST"
