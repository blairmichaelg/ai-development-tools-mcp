@echo off
echo Setting up MCP servers for Claude Code...

REM Create Claude MCP config directory if it doesn't exist
if not exist "%APPDATA%\Claude" mkdir "%APPDATA%\Claude"

REM Copy MCP configuration to Claude's config directory
copy "claude-mcp-config.json" "%APPDATA%\Claude\claude_desktop_config.json"

echo.
echo MCP servers configured for Claude Code!
echo.
echo Available servers:
echo - code-analysis-server: Code formatting and analysis tools
echo - doc-validation-server: Documentation validation and docstring generation  
echo - semantic-refactor-server: Code refactoring analysis and unused symbol detection
echo - test-runner-server: Test execution with extended timeouts
echo - critique-refine-server: AI-powered code critique and refinement
echo - code-graph-server: Code relationship and dependency analysis
echo - github: Comprehensive GitHub API integration (requires GITHUB_PERSONAL_ACCESS_TOKEN)
echo - memory: Knowledge graph and memory management
echo.
echo IMPORTANT: Make sure to set your GITHUB_PERSONAL_ACCESS_TOKEN environment variable
echo for the GitHub MCP server to work properly.
echo.
echo Example: set GITHUB_PERSONAL_ACCESS_TOKEN=your_token_here
echo.
pause