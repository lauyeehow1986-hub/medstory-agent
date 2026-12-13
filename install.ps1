$ErrorActionPreference = "Stop"
Write-Host "=== Installing MedStory v0.6 MCP Server & Agent Skills for Antigravity (Windows) ==="

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Host "Installing Astral uv..."
    irm https://astral.sh/uv/install.ps1 | iex
}

uv sync --extra dev

if (Get-Command npm -ErrorAction SilentlyContinue) {
    npm install
    npx playwright install chromium
}

$targets = @(
    Join-Path $HOME ".antigravity\skills"
    Join-Path $HOME ".gemini\skills"
)

foreach ($target in $targets) {
    New-Item -ItemType Directory -Force -Path $target | Out-Null
    Get-ChildItem -Path "skills" -Directory | ForEach-Object {
        $dest = Join-Path $target $_.Name
        if (Test-Path $dest) { Remove-Item -Recurse -Force $dest }
        Copy-Item -Recurse -Force $_.FullName $dest
    }
    Write-Host "Installed 5 MedStory Agent Skills into $target"
}

uv run pytest -v
uv run medstory-preflight
uv run python evals/run_eval_harness.py
uv run python examples/demo_build.py
Write-Host "Done! Launch stdio MCP via: uv run medstory-mcp"
Write-Host "Or Streamable HTTP MCP via: uv run medstory-mcp --http --port 8000"
