@echo off
echo Setting up MCP servers for Claude Code...

REM Copy configuration to Claude directory
copy "%~dp0claude_desktop_config.json" "%APPDATA%\Claude\claude_desktop_config.json"

echo Configuration copied to Claude directory
echo.
echo Next steps:
echo 1. Set GITHUB_PERSONAL_ACCESS_TOKEN environment variable
echo 2. Restart Claude Code
echo 3. Run /mcp to verify servers are connected
echo.
echo Setup complete!
pause