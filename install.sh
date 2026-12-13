#!/usr/bin/env bash
set -euo pipefail

echo "=== Installing MedStory v0.6 MCP Server & Agent Skills for Antigravity ==="
if ! command -v uv >/dev/null 2>&1; then
  echo "Installing Astral uv..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$HOME/.cargo/env:$PATH"
fi

uv sync --extra dev
echo "Python environment synced."

if command -v npm >/dev/null 2>&1; then
  npm install
  npx playwright install chromium
fi

for TARGET in "$HOME/.antigravity/skills" "$HOME/.gemini/skills"; do
  mkdir -p "$TARGET"
  for SKILL_DIR in skills/*; do
    SKILL_NAME="$(basename "$SKILL_DIR")"
    rm -rf "$TARGET/$SKILL_NAME"
    cp -R "$SKILL_DIR" "$TARGET/$SKILL_NAME"
  done
  echo "Installed 6 MedStory Agent Skills into $TARGET"
done

echo "Running unit tests & building golden demo..."
uv run pytest -v
uv run medstory-preflight
uv run python evals/run_eval_harness.py
uv run python examples/demo_build.py
echo "Done! Launch stdio MCP via: uv run medstory-mcp"
echo "Or Streamable HTTP MCP via: uv run medstory-mcp --http --port 8000"
