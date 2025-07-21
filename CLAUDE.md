# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 🔄 **Latest Update: July 21, 2025**
- ✅ ALL 8 MCP SERVERS SUCCESSFULLY CONNECTED AND RUNNING
- ✅ Configuration corrected in `.mcp.json` (project root)
- ✅ Fixed GitHub server with stdio subcommand
- ✅ Memory server converted from HTTP to stdio transport
- ✅ All FastMCP servers validated with proper module paths
- ✅ Environment variables: GITHUB_PERSONAL_ACCESS_TOKEN, GOOGLE_API_KEY set
- 🎯 **STATUS: ALL MCP TOOLS NOW AVAILABLE IN CLAUDE CODE**

## Repository Overview

This is a multi-project repository containing several AI-powered software engineering tools:

- **Personal Assistant Files**: Modular AI assistant with critique-refine capabilities
- **cline-tool-foundry**: MCP-based microservices for code analysis, refactoring, and testing
- **AI-self-improvement-engine**: Self-improving AI system with role-based architecture
- **fun-dead-trader**: Streamlit trading companion app
- **global-mcp-servers**: Collection of MCP servers (GitHub, memory, etc.)

## Common Development Commands

### Testing
```bash
# Personal Assistant Files
cd "Personal Assistant Files" && python -m pytest tests/ -v

# Cline Tool Foundry (most comprehensive test suite)
cd cline-tool-foundry && python -m pytest tests/ -v --cov=mcp_servers

# AI Self-Improvement Engine
cd AI-self-improvement-engine && python -m pytest src/ai_self_ext_engine/tests/ -v

# Fun Dead Trader
cd fun-dead-trader && python -m pytest tests/ -v
```

### Linting and Formatting
```bash
# Personal Assistant Files
cd "Personal Assistant Files" && black assistant/ && flake8 assistant/

# Cline Tool Foundry
cd cline-tool-foundry && black mcp_servers/ && flake8 mcp_servers/

# AI Self-Improvement Engine
cd AI-self-improvement-engine && black src/ && flake8 src/

# Fun Dead Trader
cd fun-dead-trader && black . && flake8 .
```

### Installation
```bash
# All Python projects use similar setup
cd <project-directory>
python -m venv venv
# Windows:
venv\Scripts\activate
# Install in editable mode
pip install -e .
```

### Running Applications
```bash
# Personal Assistant CLI
cd "Personal Assistant Files" && assistant <tool_name> [args]

# AI Self-Improvement Engine
cd AI-self-improvement-engine && ai-self-ext-engine run

# Fun Dead Trader Streamlit app
cd fun-dead-trader && streamlit run app.py

# Cline Tool Foundry MCP servers
cd cline-tool-foundry && python main.py <server-name> <tool-name>
```

## Architecture Patterns

### MCP (Model Context Protocol) Architecture
The cline-tool-foundry implements a microservice architecture using MCP protocol:
- Each service runs as an independent process
- Services communicate via stdio transport
- Configuration in `cline_mcp_settings.json` defines all available servers
- Servers include: code-analysis, doc-validation, semantic-refactor, test-runner, critique-refine, code-graph

### Role-Based AI Systems
Both Personal Assistant and AI Self-Improvement Engine use role-based architectures:
- **Personal Assistant**: Critic and Refiner roles with configurable strategies
- **AI Self-Improvement Engine**: ProblemIdentification, Refine, Test, and SelfReview roles

### Configuration-Driven Design
All projects rely heavily on configuration files:
- `config.json` (Personal Assistant strategies and model settings)
- `engine_config.yaml` (AI Self-Improvement Engine roles and plugins)
- `cline_mcp_settings.json` (MCP server definitions)

## Key Dependencies

### Python Projects
- **AI Models**: google-generativeai, google-cloud-aiplatform
- **Testing**: pytest, pytest-cov, pytest-asyncio, pytest-mock
- **Code Quality**: black, flake8, isort
- **ML/AI**: sentence-transformers, torch (cline-tool-foundry)
- **MCP Protocol**: fastmcp, mcp, pydantic

### TypeScript Project (gemini-cli-openai)
- **Framework**: Hono for Cloudflare Workers
- **Build**: wrangler (Cloudflare), TypeScript
- **Linting**: eslint with TypeScript support

## Environment Setup

### Required Environment Variables
```bash
# Google AI API access
GOOGLE_API_KEY="your-api-key"
GOOGLE_APPLICATION_CREDENTIALS="/path/to/service-account.json"
```

### Secret Management
- Personal Assistant: uses `secrets/.env` file
- Other projects: `.env` files in project roots
- Never commit secrets to version control

## Testing Strategy

### Test Structure
- Unit tests in `tests/` directories
- Integration tests for MCP server communication
- Mock testing for external API calls
- Coverage reporting enabled

### Special Test Configurations
- **cline-tool-foundry**: `pytest.ini` with asyncio mode, custom paths
- **Personal Assistant**: includes test tools and self-review capabilities

## Development Workflow

1. **Setup**: Create virtual environment and install dependencies
2. **Development**: Use black/flake8 for code formatting and linting
3. **Testing**: Run pytest with coverage before committing
4. **MCP Servers**: Test individual servers via main.py client
5. **Integration**: Test end-to-end workflows through CLI interfaces

## MCP Server Integration with Claude Code

This repository includes comprehensive MCP (Model Context Protocol) server integration. All servers have been configured for Claude Code compatibility.

### Quick Setup
Run the setup script to configure all MCP servers:
```bash
# Windows Command Prompt
setup-mcp-servers.bat

# Windows PowerShell  
powershell -ExecutionPolicy Bypass -File setup-mcp-servers.ps1
```

### Available MCP Servers

**Cline Tool Foundry Servers:**
- `code-analysis-server`: Code formatting, linting, and analysis tools
- `doc-validation-server`: Documentation validation and docstring generation
- `semantic-refactor-server`: Code refactoring analysis and unused symbol detection
- `test-runner-server`: Test execution with extended timeouts (600s)
- `critique-refine-server`: AI-powered code critique and refinement loops
- `code-graph-server`: Code relationship and dependency analysis

**Global MCP Servers:**
- `github`: Comprehensive GitHub API integration (100+ tools for issues, PRs, repos, etc.)
- `memory`: Knowledge graph and persistent memory management

### Manual Configuration
Copy `claude-mcp-config.json` to Claude's config directory:
```bash
# Windows
copy claude-mcp-config.json "%APPDATA%\Claude\claude_desktop_config.json"
```

### Environment Variables Required
```bash
# For GitHub MCP server
set GITHUB_PERSONAL_ACCESS_TOKEN=your_token_here
```

### Testing MCP Servers
After setup, verify servers are loaded:
```bash
claude mcp
```

Run the test script to validate server functionality:
```bash
test-mcp-servers.bat
```

## Important Notes

- All Python projects support Python 3.8+
- MCP servers run as separate processes with their own virtual environments
- GitHub MCP server requires a Personal Access Token with appropriate permissions
- Memory server provides persistent knowledge graph storage in `knowledge_graph.json`
- AI model configurations are centralized in config files
- Role-based systems allow for easy extension and customization
- Use pytest for all testing - coverage is tracked across projects