# Universal MCP Tools Setup

This repository contains Model Context Protocol (MCP) servers that can be used with any MCP-compatible agent or IDE, including Antigravity, Windsurf, and Claude Desktop.

## Quick Start

To configure the tools for your environment (Windows), run the setup script:

1.  Create a virtual environment:
    ```powershell
    cd mcp-servers
    python -m venv .venv
    ```
2.  Install dependencies:
    ```powershell
    .venv\Scripts\activate
    pip install -r code_analysis/requirements.txt
    pip install google-generativeai pytest pytest-cov pytest-asyncio pytest-mock sentence-transformers torch
    ```
3.  Run the setup script:
    ```powershell
    cd ..
    python setup_mcp.py
    ```

### 4. Configure Environment Variables
Some servers (like `critique-refine`) require API keys.
1.  Copy the template:
    ```powershell
    copy env_template .env
    ```
2.  Edit `.env` and add your keys (e.g., `GOOGLE_API_KEY`).

### 5. Verify Installation
Run the verification script to ensure all servers are operational:
```powershell
python verify_servers.py
```

## Using with Antigravity / Windsurf

Once `.mcp.json` is updated, you can point your agent to this configuration file.

### Antigravity
Ensure the `.mcp.json` file is in the root of your workspace. Antigravity should automatically detect it.

### Windsurf
Windsurf also supports `.mcp.json`. Ensure the paths in it are absolute (which the setup script handles).

## Available Servers

-   `code-analysis`: Python code analysis (linting, etc.)
-   `doc-validation`: Documentation validation
-   `critique-refine`: AI-powered code critique
-   `memory`: Knowledge graph
-   `semantic-refactor`: Refactoring tools
-   `test-analysis`: Test running tools
-   `code-graph`: Code dependency graph
-   `github`: GitHub integration (Requires `github-mcp-server` binary)

## Troubleshooting

-   **GitHub Server**: The binaries for `github-mcp-server` are missing from this repository (the directory is empty). To use GitHub tools, you will need to clone and build the server separately: `go install github.com/modelcontextprotocol/servers/github@latest` (or check the official MCP repositories). The current configuration points to a missing executable.
-   **Python Environment**: The tools rely on the python environment in `mcp-servers/.venv`. If this doesn't exist, you may need to create it using `python -m venv mcp-servers/.venv` and install dependencies.
