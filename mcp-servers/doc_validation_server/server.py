#!/usr/bin/env python3
"""
Optimized Documentation Validation MCP Server
A comprehensive toolkit for documentation analysis, validation, and generation.
"""

import sys
import os
from pathlib import Path

# Add current directory to Python path for module imports
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))

from fastmcp import FastMCP
from doc_validation_server.tools import (
    # Core validation tools
    validate_markdown,
    validate_rst,
    validate_docstrings,
    analyze_doc_coverage,
    
    # Generation tools
    generate_docstrings,
    generate_api_docs,
    generate_readme_template,
    
    # Analysis tools
    check_doc_links,
    analyze_doc_structure,
    suggest_doc_improvements,
    
    # Formatting tools
    format_docstrings,
    standardize_doc_format
)

def main():
    """Initialize and run the optimized documentation validation server."""
    
    mcp = FastMCP(name="doc-validation-server")
    
    # Core validation tools
    mcp.tool()(validate_markdown)
    mcp.tool()(validate_rst)
    mcp.tool()(validate_docstrings)
    mcp.tool()(analyze_doc_coverage)
    
    # Generation tools
    mcp.tool()(generate_docstrings)
    mcp.tool()(generate_api_docs)
    mcp.tool()(generate_readme_template)
    
    # Analysis tools
    mcp.tool()(check_doc_links)
    mcp.tool()(analyze_doc_structure)
    mcp.tool()(suggest_doc_improvements)
    
    # Formatting tools
    mcp.tool()(format_docstrings)
    mcp.tool()(standardize_doc_format)
    
    mcp.run(show_banner=False)

if __name__ == "__main__":
    main()