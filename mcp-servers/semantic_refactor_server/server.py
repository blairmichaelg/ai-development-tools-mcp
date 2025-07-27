#!/usr/bin/env python3

import sys
import logging
from pathlib import Path
from fastmcp import FastMCP

def main():
    """Initialize and run the enhanced semantic refactor server."""
    # Add current directory to Python path for module imports
    current_dir = Path(__file__).parent.parent
    sys.path.insert(0, str(current_dir))
    
    # Configure logging to stderr only
    logging.basicConfig(
        level=logging.ERROR,
        stream=sys.stderr,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Import all tools
    from semantic_refactor_server.tools import (
        # Core refactoring tools
        find_unused_symbols,
        suggest_refactoring_pattern,
        generate_code_summary,
        # Enhanced analysis tools
        analyze_code_dependencies,
        detect_code_patterns,
        suggest_performance_optimizations,
    )
    
    # Create server
    mcp = FastMCP(name="semantic-refactor-server")
    
    # Register core tools
    mcp.tool()(find_unused_symbols)
    mcp.tool()(suggest_refactoring_pattern)
    mcp.tool()(generate_code_summary)
    
    # Register enhanced tools
    mcp.tool()(analyze_code_dependencies)
    mcp.tool()(detect_code_patterns)
    mcp.tool()(suggest_performance_optimizations)
    
    # Run server
    mcp.run(show_banner=False)

if __name__ == "__main__":
    main()