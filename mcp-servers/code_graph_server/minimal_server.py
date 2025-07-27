#!/usr/bin/env python3
"""Minimal code-graph-server to test basic functionality without hanging."""

import logging
import sys
from fastmcp import FastMCP

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    stream=sys.stderr
)
logger = logging.getLogger(__name__)

def main():
    """Minimal server for testing."""
    logger.info("Starting minimal code-graph-server...")
    
    mcp = FastMCP(name="code-graph-server")
    
    @mcp.tool
    def get_index_status() -> str:
        """Get basic status."""
        return '{"status": "idle", "message": "Minimal server working"}'
    
    @mcp.tool 
    def get_symbol_definition(symbol: str) -> str:
        """Minimal symbol lookup."""
        return f'{{"symbol": "{symbol}", "status": "not_indexed", "message": "Minimal implementation"}}'
    
    @mcp.tool
    async def build_index() -> str:
        """Minimal index building."""
        return "Minimal index build - no heavy operations"
    
    @mcp.tool
    def find_references(symbol: str) -> str:
        """Minimal reference finder."""
        return f'{{"symbol": "{symbol}", "references": [], "message": "Minimal implementation"}}'
    
    @mcp.tool
    def get_call_graph(symbol: str, direction: str) -> str:
        """Minimal call graph."""
        return f'{{"symbol": "{symbol}", "direction": "{direction}", "graph": "minimal"}}'
    
    @mcp.tool
    def get_class_hierarchy(class_name: str) -> str:
        """Minimal class hierarchy."""
        return f'{{"class": "{class_name}", "hierarchy": "minimal"}}'
    
    @mcp.tool
    async def search_semantic(query: str) -> str:
        """Minimal semantic search."""
        return f'{{"query": "{query}", "results": [], "message": "Minimal implementation"}}'
    
    @mcp.tool
    def get_dependency_analysis() -> str:
        """Minimal dependency analysis."""
        return '{"dependencies": "minimal", "message": "Basic analysis"}'
    
    @mcp.tool
    def get_quality_report() -> str:
        """Minimal quality report."""
        return '{"quality": "minimal", "message": "Basic report"}'
    
    @mcp.tool
    def get_complexity_hotspots() -> str:
        """Minimal complexity analysis."""
        return '{"hotspots": [], "message": "Minimal analysis"}'
    
    try:
        logger.info("Minimal code-graph-server starting...")
        mcp.run(show_banner=False)
    except KeyboardInterrupt:
        logger.info("Server shutdown requested")
    except Exception as e:
        logger.error(f"Server error: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()