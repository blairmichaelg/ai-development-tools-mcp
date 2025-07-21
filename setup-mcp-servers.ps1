# Setup MCP servers for Claude Code
Write-Host "Setting up MCP servers for Claude Code..." -ForegroundColor Green
Write-Host ""

# Setup memory server virtual environment
Write-Host "Setting up Memory MCP Server..." -ForegroundColor Yellow
Set-Location "global-mcp-servers\memory"
if (-not (Test-Path "venv")) {
    python -m venv venv
    Write-Host "Virtual environment created for memory server" -ForegroundColor Green
}
& "venv\Scripts\Activate.ps1"
pip install fastmcp
pip install -e .
deactivate
Set-Location "..\..\"
Write-Host "Memory server setup complete!" -ForegroundColor Green
Write-Host ""

# Ensure cline-tool-foundry virtual environment is set up
Write-Host "Checking Cline Tool Foundry setup..." -ForegroundColor Yellow
Set-Location "cline-tool-foundry"
if (-not (Test-Path ".venv")) {
    python -m venv .venv
    Write-Host "Virtual environment created for cline-tool-foundry" -ForegroundColor Green
}
& ".venv\Scripts\Activate.ps1"
pip install -e .
deactivate
Set-Location ".."
Write-Host "Cline Tool Foundry setup complete!" -ForegroundColor Green
Write-Host ""

# Copy MCP configuration to Claude's config directory
Write-Host "Configuring Claude MCP settings..." -ForegroundColor Yellow
$claudeConfigDir = "$env:APPDATA\Claude"
if (-not (Test-Path $claudeConfigDir)) {
    New-Item -ItemType Directory -Path $claudeConfigDir -Force
}
Copy-Item "claude-mcp-config.json" "$claudeConfigDir\claude_desktop_config.json" -Force
Write-Host "Claude MCP configuration complete!" -ForegroundColor Green
Write-Host ""

Write-Host "===============================================" -ForegroundColor Cyan
Write-Host "MCP Server Setup Complete!" -ForegroundColor Cyan
Write-Host "===============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Available MCP servers for Claude Code:" -ForegroundColor White
Write-Host ""
Write-Host "CLINE TOOL FOUNDRY SERVERS:" -ForegroundColor Yellow
Write-Host "- code-analysis-server: Code formatting, linting, and analysis"
Write-Host "- doc-validation-server: Documentation validation and docstring generation"
Write-Host "- semantic-refactor-server: Code refactoring analysis and unused symbol detection"
Write-Host "- test-runner-server: Test execution with extended timeouts"
Write-Host "- critique-refine-server: AI-powered code critique and refinement loops"
Write-Host "- code-graph-server: Code relationship and dependency analysis"
Write-Host ""
Write-Host "GLOBAL MCP SERVERS:" -ForegroundColor Yellow
Write-Host "- github: Comprehensive GitHub API integration (requires token)"
Write-Host "- memory: Knowledge graph and persistent memory management"
Write-Host ""
Write-Host "NEXT STEPS:" -ForegroundColor Green
Write-Host "1. Set your GitHub Personal Access Token:"
Write-Host "   `$env:GITHUB_PERSONAL_ACCESS_TOKEN='your_token_here'"
Write-Host ""
Write-Host "2. Restart Claude Code to load the new MCP servers"
Write-Host ""
Write-Host "3. Test the servers by running 'claude mcp' to verify they're loaded"
Write-Host ""
Read-Host "Press Enter to continue..."