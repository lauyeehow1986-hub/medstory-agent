# Publishing MedStory (`uvx medstory-mcp` on PyPI + Official MCP Registry + Agent Skills)

## 1. Before Your First Real-World Test
1. Copy `.env.example` to `.env` and set `MEDSTORY_CONTACT_EMAIL` (plus optional free `NCBI_API_KEY` and `OPENALEX_API_KEY`).
2. Run the live pre-flight readiness check:
   ```bash
   uv run medstory-preflight --live-network
   ```
3. Inspect the FastMCP server directly over JSON-RPC via the official MCP Inspector:
   ```bash
   npm run inspect:cli   # Lists all 20 typed tools (+ 3 resources + 6 skills) via @modelcontextprotocol/inspector
   ```
4. Smoke-test any real PubMed URL or health-news link:
   ```bash
   uv run python scripts/real_world_smoke.py https://pubmed.ncbi.nlm.nih.gov/31535829/
   ```

## 2. Publish to PyPI via OIDC Trusted Publisher (Zero Static API Keys)
1. `server.json`, `README.md` (`<!-- mcp-name: ... -->`), and `mcp_server/tools/http_client.py` are pre-configured for `lauyeehow1986-hub` (if self-hosting from a fork, replace `lauyeehow1986-hub` with your GitHub username/organization).
2. On PyPI (`https://pypi.org/manage/account/publishing/`), add a Pending Trusted Publisher pointing to your GitHub repo (`medstory-agent`), workflow `release.yml`, and environment `pypi`.
3. Tag and push:
   ```bash
   git tag -a v0.6.1 -m "MedStory v0.6.1" && git push origin v0.6.1
   ```
   GitHub Actions runs `uv build`, checks that templates (`handout.js`, `.j2`, `.css`, `.js`) and all 6 `bundled_skills` are packed inside the wheel, and publishes via `pypa/gh-action-pypi-publish@release/v1`.
4. Anyone can then launch MedStory globally with zero clone:
   ```bash
   uvx --from medstory-agent medstory-mcp
   ```

## 3. Publish to the Official MCP Registry (`registry.modelcontextprotocol.io`)
1. Confirm `README.md` includes `<!-- mcp-name: io.github.lauyeehow1986-hub/medstory-mcp -->` matching `server.json`.
2. **Automated GitHub OIDC (recommended, zero static tokens):** `.github/workflows/publish-mcp-registry.yml` and `.github/workflows/release.yml` install `mcp-publisher` (`v1.8.31`) and run:
   ```bash
   ./mcp-publisher validate
   ./mcp-publisher login github-oidc
   ./mcp-publisher publish
   ```
3. **Manual local CLI (optional):** Install `mcp-publisher` (`brew install mcp-publisher` or GitHub release binary), then validate and publish:
   ```bash
   mcp-publisher validate
   mcp-publisher login github
   mcp-publisher publish
   ```

## 4. Multi-Agent Adoption (`agentskills.io` + MCP)
Ready-to-use configs are included for:
- **Antigravity IDE (Neon):** `.agents/mcp.json` + `skills/`
- **Gemini CLI / Gemini Mini:** `.gemini/settings.json` + `skills/`
- **Claude Code:** `.mcp.json` (or `claude mcp add medstory -s user -- uvx --from medstory-agent medstory-mcp`)
- **Cursor:** `.cursor/mcp.json`
- **VS Code:** `.vscode/mcp.json`
- **FastMCP CLI:** `fastmcp install claude-desktop fastmcp.json` or `fastmcp install gemini-cli fastmcp.json`
