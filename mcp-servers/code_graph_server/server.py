#!/usr/bin/env python3

import os
import sys
import logging
import asyncio
from contextlib import asynccontextmanager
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

# Global indexer instance
indexer = None

@asynccontextmanager
async def lifespan(mcp: FastMCP):
    """Manages the lifecycle of the enhanced code graph service with lazy loading."""
    global indexer
    project_root = os.getcwd()
    logger.info(f"Initializing Code Graph Service for: {project_root}")
    
    try:
        # Create indexer with minimal startup - no heavy operations
        indexer = CodeIndexer(project_root=project_root)
        logger.info("Code Graph Service ready with lazy loading")
        yield
    except Exception as e:
        logger.error(f"Failed to initialize Code Graph Service: {e}")
        raise

def main():
    """Initialize and run the enhanced code graph server."""
    
    mcp = FastMCP(name="code-graph-server", lifespan=lifespan)
    
    # Original API tools (enhanced)
    @mcp.tool
    def get_symbol_definition(symbol: str) -> str:
        """Get the definition of a symbol with enhanced metrics and analysis."""
        result = indexer.get_symbol_definition(symbol)
        if result:
            return f"Symbol: {symbol}\nFile: {result.file_path}\nSignature: {result.signature}\nDocstring: {result.docstring or 'None'}\nCode: {result.code_block}"
        return f"Symbol '{symbol}' not found in index"
    
    @mcp.tool
    def find_references(symbol: str) -> str:
        """Find references to a symbol with enhanced context and call analysis."""
        refs = indexer.find_references(symbol)
        if isinstance(refs, list):
            return "\n".join([f"{ref.file_path}:{ref.line_number} ({ref.reference_type}): {ref.code_line}" for ref in refs])
        return str(refs)
    
    @mcp.tool
    def get_call_graph(symbol: str, direction: str) -> str:
        """Get call graph for a symbol using NetworkX-powered graph analysis."""
        result = indexer.get_call_graph(symbol, direction)
        if hasattr(result, 'graph_string'):
            return result.graph_string
        return str(result)
    
    @mcp.tool
    def get_class_hierarchy(class_name: str) -> str:
        """Get class hierarchy with method complexity and inheritance analysis."""
        result = indexer.get_class_hierarchy(class_name)
        if hasattr(result, 'graph_string'):
            return result.graph_string
        return str(result)
    
    @mcp.tool
    def search_semantic(query: str) -> str:
        """Search for code semantically using sentence transformers and similarity matching."""
        results = indexer.search_semantic(query)
        if not results:
            return f"No semantic results found for query: '{query}'"
        
        formatted_results = []
        for i, hit in enumerate(results, 1):
            formatted_results.append(
                f"{i}. {hit.symbol} (score: {hit.confidence_score:.3f})\n"
                f"   File: {hit.file_path}\n"
                f"   Code: {hit.code_snippet[:100]}..."
            )
        
        return f"Semantic search results for '{query}':\n" + "\n\n".join(formatted_results)
    
    @mcp.tool
    def get_index_status() -> str:
        """Get the status of the code index with comprehensive metrics and capabilities."""
        if indexer is None:
            return "Error: Code indexer not initialized."
        try:
            status = indexer.get_index_status()
            return f"Status: {status.status}\nFiles indexed: {status.files_indexed}\nLast updated: {status.last_updated}"
        except Exception as e:
            logger.error(f"Error getting index status: {e}")
            return f"Error retrieving index status: {e}"
    
    @mcp.tool
    async def build_index() -> str:
        """Build or rebuild the comprehensive code index with all analyses."""
        if indexer is None:
            return "Error: Code indexer not initialized."
        try:
            result = await indexer.build_index()
            return result
        except Exception as e:
            logger.error(f"Error building index: {e}")
            return f"Error building index: {e}"
    
    # New enhanced tools
    @mcp.tool
    def get_dependency_analysis() -> str:
        """Get comprehensive dependency analysis including circular dependencies and critical files."""
        return indexer.get_dependency_analysis()
    
    @mcp.tool
    def get_quality_report() -> str:
        """Get comprehensive code quality report with complexity metrics and code smells."""
        return indexer.get_quality_report()
    
    @mcp.tool
    def get_complexity_hotspots() -> str:
        """Identify complexity hotspots in the codebase that need attention."""
        return indexer.get_complexity_hotspots()
    
    # Run server
    try:
        logger.info("Starting Code Graph Server...")
        mcp.run(show_banner=False)
    except KeyboardInterrupt:
        logger.info("Server shutdown requested")
    except Exception as e:
        logger.error(f"Server error: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()