# AI Development Tools MCP

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

**Enterprise-grade AI development tools powered by the Model Context Protocol (MCP)**

A comprehensive suite of specialized MCP servers providing 50+ intelligent development tools for code analysis, testing, documentation, refactoring, and more. Built for seamless integration with Claude Desktop and other MCP-compatible AI assistants.

---

## 🌟 Features

### **Core MCP Servers**

- **🔍 Code Analysis** - Advanced code quality analysis with linting, formatting, and security scanning
- **📚 Documentation Validation** - Intelligent documentation generation and validation
- **🧪 Test Runner** - Comprehensive test execution with coverage, profiling, and AI-powered failure analysis
- **🔄 Semantic Refactor** - Smart refactoring with AST analysis and unused symbol detection
- **📊 Code Graph** - Code relationship mapping and dependency analysis
- **💾 Memory Graph** - Persistent knowledge graph for project context and learning
- **🤖 GitHub Integration** - Full GitHub API access (100+ tools, Go-based)

### **Key Capabilities**

✅ **Enterprise-Grade Architecture** - 126+ symbols, 285 functions, production-ready practices  
✅ **Comprehensive Testing** - 132+ tests with 86%+ pass rate, 77%+ coverage  
✅ **Multi-Language Support** - Python 3.8+, Go 1.23.7  
✅ **Plug & Play Setup** - Automated installation and configuration  
✅ **Broad Compatibility** - Works with Claude Desktop, Cline, and MCP-compatible clients  
✅ **AI-Powered Analysis** - Google Generative AI integration for intelligent insights  
✅ **Performance Optimized** - FastMCP framework with async operations  

---

## 📋 Table of Contents

- [Quick Start](#-quick-start)
- [Installation](#-installation)
- [MCP Servers](#-mcp-servers)
- [Configuration](#-configuration)
- [Usage Examples](#-usage-examples)
- [Development](#-development)
- [Testing](#-testing)
- [Contributing](#-contributing)
- [License](#-license)

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.8+** with pip
- **Git** for cloning the repository
- **Optional**: Go 1.23.7 (for building GitHub MCP server from source)

### One-Command Setup (Windows)

```bash
git clone https://github.com/blairmichaelg/ai-development-tools-mcp.git
cd ai-development-tools-mcp
config\setup-mcp-servers.bat
```

### Quick Setup (Linux/macOS)

```bash
git clone https://github.com/blairmichaelg/ai-development-tools-mcp.git
cd ai-development-tools-mcp
python3 -m venv mcp-servers/.venv
source mcp-servers/.venv/bin/activate
find mcp-servers -name "requirements.txt" -exec pip install -r {} \;
```

### Configure Claude Desktop

Add to your Claude Desktop configuration (`~/Library/Application Support/Claude/claude_desktop_config.json` on macOS):

```json
{
  "mcpServers": {
    "code-analysis": {
      "command": "python",
      "args": ["-m", "code_analysis.server"],
      "cwd": "/path/to/ai-development-tools-mcp/mcp-servers"
    },
    "memory": {
      "command": "python",
      "args": ["-m", "memory_graph_server.main"],
      "cwd": "/path/to/ai-development-tools-mcp/mcp-servers"
    }
  }
}
```

See [Configuration](#-configuration) for complete setup.

---

## 📦 Installation

### Full Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/blairmichaelg/ai-development-tools-mcp.git
   cd ai-development-tools-mcp
   ```

2. **Set up Python environment:**
   ```bash
   # Create virtual environment
   python3 -m venv mcp-servers/.venv
   
   # Activate virtual environment
   # On Windows:
   mcp-servers\.venv\Scripts\activate
   # On Linux/macOS:
   source mcp-servers/.venv/bin/activate
   
   # Install all dependencies
   pip install -r mcp-servers/code_analysis/requirements.txt
   pip install -r mcp-servers/test_runner_server/requirements.txt
   pip install fastmcp>=2.10.6
   ```

3. **Set up environment variables:**
   ```bash
   # For GitHub integration (optional)
   export GITHUB_PERSONAL_ACCESS_TOKEN="your_token_here"
   
   # For AI-powered critique (optional)
   export GOOGLE_API_KEY="your_google_api_key"
   ```

4. **Configure MCP servers:**
   - Copy `.mcp.json` to your home directory or project root
   - Update paths to match your installation directory
   - Restart your MCP client (Claude Desktop, etc.)

### Docker Installation (Coming Soon)

```bash
docker-compose up -d
```

---

## 🛠️ MCP Servers

### 1. Code Analysis Server
**Fast code quality analysis and formatting**

- ✨ Black code formatting
- 🔍 Flake8 linting
- 🔒 Bandit security scanning
- 📝 MyPy type checking
- ⚡ Performance: ~2-3s per file

**Tools**: `format_code`, `lint_code`, `analyze_code`, `check_security`, `check_types`

### 2. Documentation Validation Server
**Intelligent documentation management**

- 📖 Docstring validation (PEP 257, Google, NumPy styles)
- 🤖 AI-powered docstring generation
- 🔗 Link validation and checking
- ⚡ Performance: ~1-2s per file

**Tools**: `validate_docstrings`, `generate_docstrings`, `check_links`, `suggest_improvements`

### 3. Test Runner Server
**Advanced test execution and analysis**

- 🧪 Multi-framework support (pytest, unittest, nose2)
- 📊 Coverage analysis with detailed reports
- ⚡ Parallel test execution
- 🎯 AI-powered failure analysis
- 🔍 Flaky test detection
- ⏱️ Performance profiling

**Tools**: `run_tests`, `discover_tests`, `analyze_coverage`, `profile_performance`, `analyze_failures`

[See full README](mcp-servers/test_runner_server/README.md)

### 4. Semantic Refactor Server
**Smart code refactoring and optimization**

- 🔄 AST-based refactoring
- 🗑️ Unused code detection
- 📦 Import optimization
- 🎯 Symbol renaming

**Tools**: `refactor_code`, `find_unused`, `optimize_imports`, `rename_symbol`

### 5. Code Graph Server
**Code relationship and dependency analysis**

- 🕸️ Call graph generation
- 📊 Dependency analysis
- 🔍 Complexity hotspots
- 📈 Quality metrics

**Tools**: `generate_call_graph`, `analyze_dependencies`, `find_hotspots`, `quality_report`

### 6. Memory Graph Server
**Persistent knowledge graph and context**

- 🧠 Entity and relationship management
- 🔍 Advanced semantic search
- 📊 Graph statistics and export
- 💾 Thread-safe operations
- ✅ 77% test coverage

**Tools**: `create_entities`, `create_relations`, `search_graph`, `export_graph`, `get_stats`

### 7. GitHub MCP Server (External)
**Complete GitHub API integration (external dependency)**

- 🔧 100+ GitHub API tools
- 📝 Issues and PRs management
- 🔍 Code search
- 📊 Repository analytics
- 🚀 Written in Go for performance

**Status**: This server is configured in `.mcp.json` but requires separate installation. See the [official GitHub MCP Server](https://github.com/modelcontextprotocol/servers) for installation instructions.

---

## ⚙️ Configuration

### Project-Scoped Configuration

The repository includes a `.mcp.json` file for project-specific MCP server configuration:

```json
{
  "mcpServers": {
    "code-analysis": {
      "command": "python",
      "args": ["-m", "code_analysis.server"],
      "cwd": "/path/to/mcp-servers",
      "env": {
        "PYTHONPATH": "/path/to/mcp-servers"
      }
    }
  }
}
```

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `GITHUB_PERSONAL_ACCESS_TOKEN` | GitHub API token for GitHub MCP server | Optional |
| `GOOGLE_API_KEY` | Google AI API key for critique-refine server | Optional |
| `PYTHONPATH` | Python path for MCP servers | Recommended |

### Server-Specific Configuration

Each MCP server supports configuration through:
- YAML files (e.g., `code_analysis/config.yaml`)
- Environment variables
- Runtime parameters

Example `config.yaml`:

```yaml
# code_analysis/config.yaml
formatting:
  line_length: 88
  skip_string_normalization: false

linting:
  max_line_length: 88
  ignore_errors: ["E501"]

security:
  severity_threshold: "medium"
```

---

## 💡 Usage Examples

### Code Analysis

```python
# Format Python code
await format_code(file_path="src/main.py", check_only=False)

# Run comprehensive linting
await lint_code(file_path="src/", recursive=True)

# Security scan
await check_security(file_path="src/", severity="high")
```

### Test Execution

```python
# Run all tests with coverage
await run_tests(
    test_target="tests/",
    coverage=True,
    parallel=True,
    output_format="json"
)

# Profile test performance
await profile_performance(
    test_target="tests/integration/",
    benchmark_mode=True
)
```

### Documentation Validation

```python
# Validate docstrings
await validate_docstrings(
    file_path="src/",
    style="google",
    recursive=True
)

# Generate missing docstrings
await generate_docstrings(
    file_path="src/utils.py",
    style="google"
)
```

### Memory Graph Operations

```python
# Create knowledge entities
await create_entities([
    {"type": "function", "name": "parse_config", "properties": {...}},
    {"type": "module", "name": "config", "properties": {...}}
])

# Search knowledge graph
await search_graph(
    query="configuration parsing",
    entity_types=["function", "module"],
    limit=10
)
```

---

## 🔧 Development

### Project Structure

```
ai-development-tools-mcp/
├── mcp-servers/              # MCP server implementations
│   ├── code_analysis/        # Code quality and formatting
│   ├── doc_validation_server/# Documentation tools
│   ├── test_runner_server/   # Test execution and analysis
│   ├── semantic_refactor_server/# Refactoring tools
│   ├── code_graph_server/    # Code analysis
│   ├── memory_graph_server/  # Knowledge graph
│   └── github-mcp-server/    # GitHub integration (Go)
├── config/                   # Configuration files
├── .mcp.json                 # MCP server configuration
├── CLAUDE.md                 # Claude Code guidance
└── README.md                 # This file
```

### Development Setup

1. **Fork and clone the repository**
2. **Create a feature branch:**
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. **Set up development environment:**
   ```bash
   python3 -m venv mcp-servers/.venv
   source mcp-servers/.venv/bin/activate
   pip install pre-commit black flake8 pytest pytest-cov pytest-asyncio mypy
   find mcp-servers -name "requirements.txt" -exec pip install -r {} \;
   ```

4. **Install pre-commit hooks:**
   ```bash
   pip install pre-commit
   pre-commit install
   ```

5. **Make your changes and test:**
   ```bash
   # Format code
   black mcp-servers/
   
   # Run linting
   flake8 mcp-servers/
   
   # Run tests
   pytest mcp-servers/ -v --cov
   ```

### Code Style

- **Python**: Follow PEP 8, use Black formatter (line length: 88)
- **Type Hints**: Use type hints for all public APIs
- **Docstrings**: Google-style docstrings for all public functions/classes
- **Testing**: Maintain 80%+ test coverage

---

## 🧪 Testing

### Run All Tests

```bash
# Activate virtual environment
source mcp-servers/.venv/bin/activate

# Run all tests with coverage
pytest mcp-servers/ -v --cov --cov-report=html
```

### Run Specific Server Tests

```bash
# Memory graph server tests
pytest mcp-servers/memory_graph_server/tests/ -v

# Code analysis server tests  
pytest mcp-servers/code_analysis/tests/ -v

# Test runner server tests
pytest mcp-servers/test_runner_server/tests/ -v
```

### Test Coverage

Current test coverage:
- **Memory Graph Server**: 77% ✅
- **Doc Validation Server**: 76% ✅
- **Code Graph Server**: 86% ✅
- **Test Runner Server**: 95% ✅
- **Overall**: 86%+ pass rate across 132 tests

---

## 📚 Documentation

- **[CLAUDE.md](CLAUDE.md)** - Comprehensive guidance for Claude Desktop integration
- **[CONTRIBUTING.md](CONTRIBUTING.md)** - Contribution guidelines
- **[CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)** - Community code of conduct
- **[SECURITY.md](SECURITY.md)** - Security policy and vulnerability reporting
- **[Test Runner Server](mcp-servers/test_runner_server/README.md)** - Detailed test runner documentation

---

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guidelines](CONTRIBUTING.md) for details on:

- Code of Conduct
- Development workflow
- Pull request process
- Coding standards
- Testing requirements

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **[FastMCP](https://github.com/jlowin/fastmcp)** - MCP server framework
- **[Model Context Protocol](https://modelcontextprotocol.io/)** - MCP specification
- **[Anthropic Claude](https://www.anthropic.com/)** - AI assistance
- **Python Testing Ecosystem** - pytest, coverage.py, and related tools
- **Go GitHub Library** - github.com/google/go-github

---

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/blairmichaelg/ai-development-tools-mcp/issues)
- **Discussions**: [GitHub Discussions](https://github.com/blairmichaelg/ai-development-tools-mcp/discussions)
- **Documentation**: See [CLAUDE.md](CLAUDE.md) and individual server READMEs

---

## 🗺️ Roadmap

- [ ] Docker and docker-compose support
- [ ] Additional MCP servers (code generation, deployment, monitoring)
- [ ] Web-based dashboard for server management
- [ ] Automated server health checks and monitoring
- [ ] Plugin marketplace and registry
- [ ] Enhanced AI integration with multiple providers
- [ ] Performance benchmarking suite
- [ ] Multi-language support (JavaScript, TypeScript, Java, etc.)

---

**Built with ❤️ for the AI development community**
