@echo off
echo Setting up MCP servers for Claude Code...
echo.

REM Setup memory server virtual environment
echo Setting up Memory MCP Server...
cd "global-mcp-servers\memory"
if not exist "venv" (
    python -m venv venv
    echo Virtual environment created for memory server
)
call venv\Scripts\activate
pip install fastmcp
pip install -e .
deactivate
cd ..\..
echo Memory server setup complete!
echo.

REM Ensure cline-tool-foundry virtual environment is set up
echo Checking Cline Tool Foundry setup...
cd "cline-tool-foundry"
if not exist ".venv" (
    python -m venv .venv
    echo Virtual environment created for cline-tool-foundry
)
call .venv\Scripts\activate
pip install -e .
deactivate
cd ..
echo Cline Tool Foundry setup complete!
echo.

REM Copy MCP configuration to Claude's config directory
echo Configuring Claude MCP settings...
if not exist "%APPDATA%\Claude" mkdir "%APPDATA%\Claude"
copy "claude-mcp-config.json" "%APPDATA%\Claude\claude_desktop_config.json"
echo Claude MCP configuration complete!
echo.

echo ===============================================
echo MCP Server Setup Complete!
echo ===============================================
echo.
echo Available MCP servers for Claude Code:
echo.
echo CLINE TOOL FOUNDRY SERVERS:
echo - code-analysis-server: Code formatting, linting, and analysis
echo - doc-validation-server: Documentation validation and docstring generation  
echo - semantic-refactor-server: Code refactoring analysis and unused symbol detection
echo - test-runner-server: Test execution with extended timeouts
echo - critique-refine-server: AI-powered code critique and refinement loops
echo - code-graph-server: Code relationship and dependency analysis
echo.
echo GLOBAL MCP SERVERS:
echo - github: Comprehensive GitHub API integration (requires token)
echo - memory: Knowledge graph and persistent memory management
echo.
echo NEXT STEPS:
echo 1. Set your GitHub Personal Access Token:
echo    set GITHUB_PERSONAL_ACCESS_TOKEN=your_token_here
echo.
echo 2. Restart Claude Code to load the new MCP servers
echo.
echo 3. Test the servers by running 'claude mcp' to verify they're loaded
echo.
pause