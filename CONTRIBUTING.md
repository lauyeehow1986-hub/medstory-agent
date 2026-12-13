# Contributing to MedStory (`medstory-agent`)

Thank you for helping make peer-reviewed medical evidence understandable, accessible, and safe for lay patients worldwide!

## Core Engineering Principles
1. **Fat-MCP / Thin-Skill:** Never ask an LLM to perform clinical risk arithmetic, lab unit conversion, QR encoding, or raw HTML/ARIA generation. Keep all deterministic checks and renderers inside `mcp_server/`.
2. **Patient Safety First:** Any change touching clinical math (`clinical_math.py`), localization (`safe_localize.py`, `ontology_glossary.py`), or readability (`readability.py`) must add unit tests and pass the 14-case Clinical Safety Evaluation Harness.
3. **Zero WCAG 2.2 AA Regressions:** Any template edit (`index.html.j2`, `handout.html.j2`, `styles.css`, `app.js`) must pass `npm run test:a11y` (Playwright + `@axe-core/playwright`) across English Plain, Easy Read, mobile SC 1.4.12 spacing, A4 handout, and Arabic RTL.

## Local Development Workflow
```bash
uv sync --extra dev
uv run ruff check mcp_server tests evals examples
uv run pytest -v
uv run python evals/run_eval_harness.py
uv run python examples/demo_build.py
npm run test:a11y
```

## Pull Request Guidelines
- Use clear, atomic commits (Conventional Commits recommended: `feat:`, `fix:`, `a11y:`, `clinical:`, `docs:`, `test:`).
- Update `CHANGELOG.md` under `[Unreleased]` for user-visible additions.
- By submitting a Pull Request, you agree that your contribution is licensed under the Apache License 2.0 (`LICENSE`).
