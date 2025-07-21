# System Architecture: Cline Tool Foundry

This document outlines the architecture of the Cline Tool Foundry, a modular ecosystem for AI-powered software engineering tools.

## 1. High-Level Overview

The project is not a single application but a **foundry** of independent, specialized **MCP (Model-Context-Protocol) servers**. Each server runs as a separate microservice, providing a specific set of tools that can be accessed by a compatible client.

This distributed architecture is designed for:

*   **Modularity:** Each server can be developed, tested, and deployed independently.
*   **Scalability:** New tools and capabilities can be added by creating new servers without modifying existing ones.
*   **Flexibility:** Different clients can connect to the servers to leverage their tools.

## 2. Core Components

*   **`mcp_servers/`**: This directory contains the source code for all the microservices.
    *   Each subdirectory (e.g., `critique_refine/`, `code_analysis_server/`) is a self-contained Python project with its own dependencies (`requirements.txt`) and server logic (`server.py`).
*   **`cline_mcp_settings.json`**: This is the central configuration file for the entire foundry. It tells clients where to find each MCP server and how to start them. It is critical for the system's operation.
*   **`main.py` (The Orchestrator Client)**: This script is now the primary user-facing entry point. It functions as a full-featured **client** that can connect to any of the MCP servers to execute tasks based on command-line input. It uses `asyncio` for robust asynchronous communication with the server subprocesses.
*   **`GEMINI.md`**: The primary source of truth for me, the AI assistant. It contains the project vision, technical standards, and my operational workflow.

## 3. How It Works: A Typical Workflow

1.  **Client Invocation:** The user (or an AI agent like me) runs a client script (like `test_client.py` or the future `main.py`).
2.  **Server Spawning:** The client reads `cline_mcp_settings.json` to get the configuration for the required server (e.g., `critique_refine`). It then spawns the server as a subprocess, connecting to its `stdio` streams.
3.  **Client-Server Communication:** The client uses the `mcp` library's `ClientSession` to initialize a connection and send a request to the server.
4.  **Task Execution:** The MCP server receives the request, performs its specialized task (e.g., runs the critique-refine loop), and sends the results back to the client.
5.  **Output:** The client displays the final output to the user and terminates the server subprocess.

## 4. Extending the Foundry

To add a new set of tools to the foundry:

1.  Create a new subdirectory within `mcp_servers/`.
2.  Develop a new Python-based MCP server within that directory, including its own `server.py` and `requirements.txt`.
3.  Define the tools and capabilities the server provides.
4.  Add a new entry for your server in the `cline_mcp_settings.json` file so clients can discover and run it.
5.  Create a corresponding test client (e.g., `test_new_server_client.py`) to verify its functionality.