#!/usr/bin/env python3
"""
Optimized Code Analysis MCP Server
A comprehensive toolkit for code analysis, quality assessment, and improvement.
"""

import sys
import os
from pathlib import Path

# Add current directory to Python path for module imports
current_dir = Path(__file__).parent.parent
sys.path.insert(0, str(current_dir))

from fastmcp import FastMCP
from code_analysis.tools import (
    # Core analysis tools
    analyze_code_quality,
    analyze_code_structure,
    analyze_code_metrics,
    analyze_security_issues,
    # Formatting and fixing tools
    format_code,
    fix_code_issues,
    optimize_imports,
    # Code understanding tools
    extract_code_elements,
    generate_code_summary,
    detect_code_patterns,
    # Interactive tools
    execute_code_safely,
    generate_test_cases,
    suggest_refactoring,
    # Utility tools
    validate_syntax,
    compare_code_files,
    get_code_dependencies,
)


def main():
    """Initialize and run the optimized code analysis server."""

    mcp = FastMCP(name="code-analysis-server")

    # Register all tools using proper decorator pattern
    mcp.tool()(analyze_code_quality)
    mcp.tool()(analyze_code_structure)
    mcp.tool()(analyze_code_metrics)
    mcp.tool()(analyze_security_issues)

    mcp.tool()(format_code)
    mcp.tool()(fix_code_issues)
    mcp.tool()(optimize_imports)

    mcp.tool()(extract_code_elements)
    mcp.tool()(generate_code_summary)
    mcp.tool()(detect_code_patterns)

    mcp.tool()(execute_code_safely)
    mcp.tool()(generate_test_cases)
    mcp.tool()(suggest_refactoring)

    mcp.tool()(validate_syntax)
    mcp.tool()(compare_code_files)
    mcp.tool()(get_code_dependencies)

    mcp.run(show_banner=False)


if __name__ == "__main__":
    main()
