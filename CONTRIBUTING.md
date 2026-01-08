# Contributing to AI Development Tools MCP

Thank you for your interest in contributing to AI Development Tools MCP! This document provides guidelines and instructions for contributing to this project.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Process](#development-process)
- [Pull Request Process](#pull-request-process)
- [Coding Standards](#coding-standards)
- [Testing Requirements](#testing-requirements)
- [Documentation](#documentation)
- [Community](#community)

## Code of Conduct

This project adheres to a [Code of Conduct](CODE_OF_CONDUCT.md). By participating, you are expected to uphold this code. Please report unacceptable behavior to the project maintainers.

## Getting Started

### Prerequisites

- Python 3.8 or higher
- Git
- Basic understanding of MCP (Model Context Protocol)
- Familiarity with async Python programming

### Setting Up Development Environment

1. **Fork the repository** on GitHub

2. **Clone your fork:**
   ```bash
   git clone https://github.com/YOUR_USERNAME/ai-development-tools-mcp.git
   cd ai-development-tools-mcp
   ```

3. **Add upstream remote:**
   ```bash
   git remote add upstream https://github.com/blairmichaelg/ai-development-tools-mcp.git
   ```

4. **Create a virtual environment:**
   ```bash
   python3 -m venv mcp-servers/.venv
   source mcp-servers/.venv/bin/activate  # On Windows: mcp-servers\.venv\Scripts\activate
   ```

5. **Install development dependencies:**
   ```bash
   pip install -r mcp-servers/requirements-dev.txt
   pip install pre-commit black flake8 pytest pytest-cov pytest-asyncio
   ```

6. **Install pre-commit hooks:**
   ```bash
   pre-commit install
   ```

## Development Process

### Branching Strategy

- `main` - Stable, production-ready code
- `develop` - Integration branch for features
- `feature/*` - New features
- `bugfix/*` - Bug fixes
- `hotfix/*` - Urgent production fixes

### Workflow

1. **Create a feature branch:**
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes:**
   - Write code following our [coding standards](#coding-standards)
   - Add tests for new functionality
   - Update documentation as needed

3. **Commit your changes:**
   ```bash
   git add .
   git commit -m "feat: add new feature description"
   ```

   Use conventional commit messages:
   - `feat:` - New feature
   - `fix:` - Bug fix
   - `docs:` - Documentation changes
   - `style:` - Code style changes (formatting, etc.)
   - `refactor:` - Code refactoring
   - `test:` - Adding or updating tests
   - `chore:` - Maintenance tasks

4. **Keep your branch updated:**
   ```bash
   git fetch upstream
   git rebase upstream/main
   ```

5. **Push to your fork:**
   ```bash
   git push origin feature/your-feature-name
   ```

## Pull Request Process

### Before Submitting

1. **Run all tests:**
   ```bash
   pytest mcp-servers/ -v --cov --cov-report=term-missing
   ```

2. **Run linting:**
   ```bash
   black mcp-servers/
   flake8 mcp-servers/
   ```

3. **Check type hints:**
   ```bash
   mypy mcp-servers/
   ```

4. **Update documentation:**
   - Update README.md if adding new features
   - Add docstrings to new functions/classes
   - Update CLAUDE.md if relevant

### Submitting a Pull Request

1. **Create a pull request** from your fork to `upstream/main`

2. **Fill out the PR template** with:
   - Clear description of changes
   - Related issue numbers (if applicable)
   - Testing performed
   - Breaking changes (if any)
   - Screenshots (for UI changes)

3. **Ensure CI passes:**
   - All tests pass
   - Code coverage meets requirements (80%+)
   - Linting passes
   - No security vulnerabilities

4. **Address review feedback:**
   - Respond to comments
   - Make requested changes
   - Push updates to your branch

5. **Squash commits** (if requested):
   ```bash
   git rebase -i HEAD~n  # n = number of commits
   git push -f origin feature/your-feature-name
   ```

### PR Review Criteria

- **Code Quality**: Follows coding standards, well-structured, readable
- **Testing**: Adequate test coverage, tests pass
- **Documentation**: Clear docstrings, updated docs
- **Performance**: No significant performance degradation
- **Security**: No security vulnerabilities introduced
- **Compatibility**: Works across supported platforms

## Coding Standards

### Python Style Guide

Follow **PEP 8** with these specific guidelines:

#### Formatting

- Use **Black** for code formatting (line length: 88)
- Use **isort** for import sorting
- Maximum line length: 88 characters
- Use double quotes for strings

#### Naming Conventions

```python
# Classes: PascalCase
class CodeAnalyzer:
    pass

# Functions/methods: snake_case
def analyze_code(file_path: str) -> dict:
    pass

# Constants: UPPER_SNAKE_CASE
MAX_WORKERS = 4

# Private: _leading_underscore
def _internal_helper():
    pass
```

#### Type Hints

Use type hints for all public APIs:

```python
from typing import List, Dict, Optional, Union

def process_files(
    file_paths: List[str],
    options: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Process multiple files with given options.
    
    Args:
        file_paths: List of file paths to process
        options: Optional processing options
        
    Returns:
        Dictionary containing processing results
        
    Raises:
        ValueError: If file_paths is empty
        FileNotFoundError: If any file doesn't exist
    """
    pass
```

#### Docstrings

Use **Google-style** docstrings:

```python
def complex_function(param1: str, param2: int, param3: bool = False) -> Dict[str, Any]:
    """One-line summary of function.
    
    More detailed description if needed. Explain what the function does,
    any important behaviors, and edge cases.
    
    Args:
        param1: Description of param1
        param2: Description of param2
        param3: Optional parameter, defaults to False
        
    Returns:
        Dictionary containing:
            - key1: Description of key1
            - key2: Description of key2
            
    Raises:
        ValueError: When param2 is negative
        RuntimeError: When operation fails
        
    Examples:
        >>> result = complex_function("test", 42)
        >>> print(result["key1"])
        'value1'
    """
    pass
```

#### Error Handling

```python
# Use specific exceptions
raise ValueError(f"Invalid input: {input_value}")

# Provide context in error messages
try:
    result = process_data(data)
except ProcessingError as e:
    raise RuntimeError(f"Failed to process {data_id}: {e}") from e

# Use logging for debugging
import logging
logger = logging.getLogger(__name__)

logger.debug("Processing started")
logger.info(f"Processed {count} items")
logger.warning("Deprecated feature used")
logger.error(f"Failed to process: {error}")
```

#### Async/Await

```python
# Use async/await for I/O operations
async def fetch_data(url: str) -> Dict[str, Any]:
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as response:
            return await response.json()

# Use asyncio.gather for parallel operations
results = await asyncio.gather(
    fetch_data(url1),
    fetch_data(url2),
    fetch_data(url3)
)
```

### MCP Server Guidelines

#### Server Structure

```python
from fastmcp import FastMCP

mcp = FastMCP("server-name")

@mcp.tool()
async def tool_name(param: str) -> dict:
    """Tool description.
    
    Args:
        param: Parameter description
        
    Returns:
        Result dictionary
    """
    # Implementation
    return {"status": "success"}
```

#### Error Handling

```python
@mcp.tool()
async def safe_tool(file_path: str) -> dict:
    """Tool with proper error handling."""
    try:
        # Validate input
        if not file_path:
            return {
                "success": False,
                "error": "file_path is required"
            }
        
        # Perform operation
        result = await process_file(file_path)
        
        return {
            "success": True,
            "data": result
        }
    except FileNotFoundError:
        return {
            "success": False,
            "error": f"File not found: {file_path}"
        }
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        return {
            "success": False,
            "error": str(e)
        }
```

## Testing Requirements

### Test Coverage

- Maintain **80%+ code coverage** for all new code
- 100% coverage for critical paths
- Test both success and error cases

### Test Structure

```python
import pytest
from unittest.mock import Mock, patch

class TestCodeAnalyzer:
    """Test suite for CodeAnalyzer."""
    
    @pytest.fixture
    def analyzer(self):
        """Create analyzer instance for testing."""
        return CodeAnalyzer()
    
    def test_analyze_valid_file(self, analyzer):
        """Test analysis of valid Python file."""
        result = analyzer.analyze("test_file.py")
        assert result["success"] is True
        assert "metrics" in result
    
    def test_analyze_nonexistent_file(self, analyzer):
        """Test analysis of non-existent file."""
        with pytest.raises(FileNotFoundError):
            analyzer.analyze("nonexistent.py")
    
    @pytest.mark.asyncio
    async def test_async_operation(self, analyzer):
        """Test async operation."""
        result = await analyzer.async_analyze("file.py")
        assert result is not None
```

### Running Tests

```bash
# Run all tests
pytest mcp-servers/ -v

# Run with coverage
pytest mcp-servers/ --cov --cov-report=html

# Run specific test file
pytest mcp-servers/code_analysis/tests/test_tools.py -v

# Run tests matching pattern
pytest -k "test_analyze" -v
```

## Documentation

### Code Documentation

- All public functions/classes must have docstrings
- Use Google-style docstring format
- Include examples in docstrings where helpful
- Keep documentation in sync with code

### README Updates

Update relevant README files when:
- Adding new features
- Changing APIs
- Adding new dependencies
- Updating configuration

### CLAUDE.md Updates

Update CLAUDE.md when:
- Adding new development commands
- Changing project structure
- Adding new dependencies
- Updating development workflows

## Community

### Getting Help

- **Issues**: For bugs and feature requests
- **Discussions**: For questions and general discussion
- **Pull Requests**: For code contributions

### Code Review

All contributions require code review:
- Be respectful and constructive
- Focus on the code, not the person
- Explain reasoning for suggestions
- Acknowledge good practices

### Recognition

Contributors will be:
- Listed in project contributors
- Acknowledged in release notes
- Credited in relevant documentation

## Questions?

If you have questions about contributing:
1. Check existing documentation
2. Search closed issues and PRs
3. Ask in GitHub Discussions
4. Open a new issue with the "question" label

Thank you for contributing to AI Development Tools MCP! 🎉
