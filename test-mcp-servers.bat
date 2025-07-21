@echo off
echo Testing MCP Servers...
echo.

echo Testing Code Analysis Server...
cd "cline-tool-foundry"
call .venv\Scripts\activate
echo Testing with a simple Python file...
echo def test_function(): pass > temp_test.py
python -m mcp_servers.code_analysis_server.server --test 2>nul
if %errorlevel% equ 0 (
    echo [OK] Code Analysis Server is working
) else (
    echo [ERROR] Code Analysis Server failed
)
del temp_test.py 2>nul
deactivate
cd ..
echo.

echo Testing Memory Server...
cd "global-mcp-servers\memory"
call venv\Scripts\activate
echo Testing memory server startup...
timeout /t 2 /nobreak >nul
python main.py --test 2>nul
if %errorlevel% equ 0 (
    echo [OK] Memory Server is working
) else (
    echo [ERROR] Memory Server failed - this is normal if fastmcp is not installed
)
deactivate
cd ..\..
echo.

echo Testing GitHub Server...
if exist "global-mcp-servers\github-mcp-server\github-mcp-server.exe" (
    echo [OK] GitHub MCP Server executable found
    if defined GITHUB_PERSONAL_ACCESS_TOKEN (
        echo [OK] GitHub token is configured
    ) else (
        echo [WARNING] GITHUB_PERSONAL_ACCESS_TOKEN not set
    )
) else (
    echo [ERROR] GitHub MCP Server executable not found
)
echo.

echo ===============================================
echo MCP Server Test Complete!
echo ===============================================
echo.
echo To verify with Claude Code, run: claude mcp
echo.
pause