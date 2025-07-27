#!/usr/bin/env python3

import os
import sys
import logging
from pathlib import Path
from fastmcp import FastMCP

# Add current directory to Python path for module imports
current_dir = Path(__file__).parent.parent
sys.path.insert(0, str(current_dir))

from code_graph_server.tools import CodeIndexer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    stream=sys.stderr
)
logger = logging.getLogger(__name__)

def main():
    """Minimal test server without lifespan manager."""
    
    # Create indexer directly without lifespan complications
    project_root = os.getcwd()
    logger.info(f"Creating indexer for: {project_root}")
    indexer = CodeIndexer(project_root=project_root)
    logger.info("Indexer created successfully")
    
    mcp = FastMCP(name="code-graph-test")
    
    @mcp.tool
    def get_index_status() -> str:
        """Simple test of index status."""
        try:
            status = indexer.get_index_status()
            return f"Status: {status.status}, Files: {status.files_indexed}, Updated: {status.last_updated}"
        except Exception as e:
            return f"Error: {e}"
    
    @mcp.tool  
    def test_simple() -> str:
        """Ultra simple test."""
        return "Hello from code-graph test server!"
    
    # Run server
    try:
        logger.info("Starting minimal test server...")
        mcp.run(show_banner=False)
    except Exception as e:
        logger.error(f"Server error: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()