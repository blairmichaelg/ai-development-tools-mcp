# AI Development Tools MCP

Multi-project AI development tools with comprehensive MCP server integration for Claude Code. Includes 8 MCP servers: code analysis, documentation, refactoring, testing, critique-refine, code graph analysis, GitHub integration, and memory management.

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![MCP Protocol](https://img.shields.io/badge/MCP-Model%20Context%20Protocol-orange)](https://modelcontextprotocol.io)

---

## Overview

A suite of **8 specialized MCP (Model Context Protocol) servers** that extend AI coding assistants with deep development tooling. Each server provides focused capabilities — from static analysis and test execution to AI-powered code critique and persistent knowledge graphs.

Built for use with Claude Code, Windsurf, Antigravity, and any MCP-compatible agent.

## Architecture

```
ai-development-tools-mcp/
|-- mcp-servers/
|   |-- code_analysis/          # Linting, formatting, static analysis
|   |-- doc_validation_server/  # Documentation quality validation
|   |-- critique_refine/        # AI-powered code review (13 specialist roles)
|   |-- semantic_refactor_server/ # AST-based refactoring analysis
|   |-- test_runner_server/     # Test execution with framework detection
|   |-- code_graph_server/      # Dependency graph and complexity analysis
|   |-- memory_graph_server/    # Persistent knowledge graph
|   |-- github-mcp-server/      # GitHub API integration (Go)
|   +-- .venv/                  # Shared virtual environment
|-- config/                     # Centralized configuration
|-- setup_mcp.py                # Automated setup script
+-- .mcp.json                   # Server configuration
```

## MCP Servers

| Server | Tools | Description |
|--------|-------|-------------|
| **code-analysis** | flake8, pylint, mypy, bandit, black, isort | Multi-tool Python static analysis and formatting |
| **doc-validation** | 12 validators | Documentation quality, docstring coverage, link checking |
| **critique-refine** | 13 AI roles | AI-powered code critique with strategy patterns and Google Generative AI |
| **semantic-refactor** | AST analyzers | Unused symbol detection, complexity analysis, modular refactoring |
| **test-runner** | pytest integration | Framework detection, progressive timeouts, project scope detection |
| **code-graph** | 3 analyzers | Dependency graph, call graph, class hierarchy, complexity hotspots |
| **memory** | Knowledge graph | Persistent entity/relation storage, advanced search, graph export |
| **github** | 100+ API tools | Full GitHub API via Go binary (issues, PRs, repos, actions) |

## Quick Start

### Prerequisites

- Python 3.11+
- Go 1.23+ (for GitHub MCP server, optional)

### Installation

```bash
# Clone the repo
git clone https://github.com/blairmichaelg/ai-development-tools-mcp.git
cd ai-development-tools-mcp

# Create virtual environment
cd mcp-servers
python -m venv .venv

# Activate (Windows)
.venv\Scripts\activate
# Activate (macOS/Linux)
source .venv/bin/activate

# Install dependencies
pip install -r code_analysis/requirements.txt
pip install google-generativeai pytest pytest-cov pytest-asyncio pytest-mock sentence-transformers torch

# Run automated setup
cd ..
python setup_mcp.py
```

### Environment Variables

```bash
# For GitHub MCP server
GITHUB_PERSONAL_ACCESS_TOKEN=your_token_here

# For AI-powered critique-refine server
GOOGLE_API_KEY=your_google_api_key
```

### Verify Installation

```bash
python verify_servers.py
```

## Usage with AI Assistants

### Claude Code

The `.mcp.json` file in the project root configures all servers automatically. Restart Claude Code and run `/mcp` to verify connectivity.

### Windsurf / Antigravity

Place `.mcp.json` in your workspace root. Both tools auto-detect MCP server configurations.

## Testing

132 comprehensive tests across 8 test suites with 86%+ pass rate:

```bash
# Run all tests
cd mcp-servers
python -m pytest -v

# Run with coverage
python -m pytest --cov=memory_graph_server --cov-report=term-missing
```

### Test Coverage Highlights

| Server | Coverage | Tests |
|--------|----------|-------|
| test-runner | 95% | Framework detection, scope handling |
| code-graph | 86% | Graph analysis, complexity metrics |
| memory | 77% | API methods, concurrency, error handling |
| doc-validation | 76% | Validator classes, link checking |

## Key Technical Decisions

- **FastMCP framework** for all Python servers — fast startup, clean tool registration
- **Shared virtual environment** across all Python servers to reduce disk usage
- **AST caching** in semantic-refactor for repeated analysis performance
- **Thread-safe knowledge graph** with RLock synchronization and atomic file operations
- **Progressive timeouts** in test-runner to handle MCP communication stability

## License

MIT
