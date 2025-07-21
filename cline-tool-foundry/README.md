# Cline Tool Foundry

Welcome to the Cline Tool Foundry, a modular ecosystem for creating and running AI-powered software engineering tools. This project is not a single application but a collection of specialized microservices that provide advanced capabilities for code analysis, generation, refactoring, and more.

## Core Concept

The foundry is built on the **Model Context Protocol (MCP)**. Each toolset is implemented as an independent MCP server that can be run as a background process. A client application (or an AI assistant) can then connect to these servers to access their specialized tools.

This microservice architecture makes the system highly modular, extensible, and scalable.

## Getting Started

### 1. Installation

First, set up the Python virtual environment and install the required dependencies:

```bash
# Create and activate the virtual environment
python -m venv .venv
# On Windows
.venv\Scripts\activate
# On macOS/Linux
source .venv/bin/activate

# Install root dependencies
pip install .
```

### 2. Configuration

Ensure you have a `.env` file in the project root with your Google API key:

```env
GOOGLE_API_KEY="your-api-key"
```

The behavior and location of the MCP servers are defined in `cline_mcp_settings.json`. This file is critical for the system to operate correctly.

### 3. Testing the Servers

You can test the functionality of the operational servers using the `main.py` client.

#### Critique-Refine Server

This server can analyze and improve text content.

```bash
# Run the server via the main client
python main.py critique-refine-server run_critique_refine_loop
```

#### Code Analysis Server

This server can analyze Python code for issues using `flake8`.

```bash
# Run the server via the main client (example tool call)
# Note: Replace 'analyze_code' and its arguments with actual tools and parameters
# once the code_analysis_server's tools are fully integrated and documented.
python main.py code-analysis-server analyze_code --args "file=your_code.py"
```

## Next Steps

With the `critique-refine-server` and `code_analysis_server` now operational and callable via `main.py`, the next phase of the project involves:

1.  Systematically fixing and testing the remaining MCP servers.
2.  Further enhancing the `main.py` client to provide more user-friendly argument parsing and interactive features.

## Architecture

For a detailed explanation of the project's architecture, including how to add new servers and tools, please see the [**System Architecture documentation**](./docs/architecture.md).
