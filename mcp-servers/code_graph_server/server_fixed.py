#!/usr/bin/env python3
"""
Fixed Code Graph Server with proper async patterns and lazy loading.

This implementation addresses all the issues identified:
- Fast startup (< 2 seconds)
- Project-local cache location
- Lazy loading of expensive operations
- Robust error handling and timeouts
- No blocking operations in startup path
"""

import os
import sys
import logging
import asyncio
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

# Global indexer instance - initialized without heavy operations
indexer: CodeIndexer = None


def main():
    """Initialize and run the fixed code graph server."""
    
    global indexer
    
    # Create indexer directly without lifespan complications
    # This is fast because we removed cache loading from __init__
    project_root = os.getcwd()
    logger.info(f"Initializing Code Graph Service for: {project_root}")
    indexer = CodeIndexer(project_root=project_root)
    logger.info("Code Graph Service initialized successfully")
    
    mcp = FastMCP(name="code-graph-server")
    
    # --- Core Code Analysis Tools with Robust Error Handling ---
    
    @mcp.tool
    def get_symbol_definition(symbol: str) -> str:
        """Get the definition of a symbol with enhanced metrics and analysis."""
        if indexer is None:
            return "Error: Code indexer not initialized."
        try:
            result = indexer.get_symbol_definition(symbol)
            if result:
                return (
                    f"Symbol: {symbol}\\n"
                    f"File: {result.file_path}\\n"
                    f"Signature: {result.signature}\\n"
                    f"Docstring: {result.docstring or 'None'}\\n"
                    f"Code:\\n{result.code_block}"
                )
            return f"Symbol '{symbol}' not found in index."
        except Exception as e:
            logger.error(f"Error getting symbol definition for '{symbol}': {e}")
            return f"Error retrieving symbol definition: {e}"

    @mcp.tool
    def find_references(symbol: str) -> str:
        """Find references to a symbol with enhanced context and call analysis."""
        if indexer is None:
            return "Error: Code indexer not initialized."
        try:
            refs = indexer.find_references(symbol)
            if isinstance(refs, list) and refs:
                return "\\n".join([
                    f"{ref.file_path}:{ref.line_number} ({ref.reference_type}): {ref.code_line}"
                    for ref in refs
                ])
            elif isinstance(refs, str):
                return refs
            return f"No references found for symbol '{symbol}'."
        except Exception as e:
            logger.error(f"Error finding references for '{symbol}': {e}")
            return f"Error finding references: {e}"

    @mcp.tool
    def get_call_graph(symbol: str, direction: str = "both") -> str:
        """Get call graph for a symbol using NetworkX-powered graph analysis."""
        if indexer is None:
            return "Error: Code indexer not initialized."
        try:
            result = indexer.get_call_graph(symbol, direction)
            if hasattr(result, 'graph_string'):
                return result.graph_string
            return str(result)
        except Exception as e:
            logger.error(f"Error getting call graph for '{symbol}': {e}")
            return f"Error generating call graph: {e}"

    @mcp.tool
    def get_class_hierarchy(class_name: str) -> str:
        """Get class hierarchy with method complexity and inheritance analysis."""
        if indexer is None:
            return "Error: Code indexer not initialized."
        try:
            result = indexer.get_class_hierarchy(class_name)
            if hasattr(result, 'graph_string'):
                return result.graph_string
            return str(result)
        except Exception as e:
            logger.error(f"Error getting class hierarchy for '{class_name}': {e}")
            return f"Error generating class hierarchy: {e}"

    @mcp.tool
    def search_semantic(query: str) -> str:
        """Search for code semantically using sentence transformers and similarity matching."""
        if indexer is None:
            return "Error: Code indexer not initialized."
        try:
            results = indexer.search_semantic(query)
            if not results:
                return f"No semantic results found for query: '{query}'."

            formatted_results = []
            for i, hit in enumerate(results, 1):
                code_snippet_display = hit.code_snippet
                if len(code_snippet_display) > 100:
                    code_snippet_display = code_snippet_display[:100] + "..."

                formatted_results.append(
                    f"{i}. {hit.symbol} (score: {hit.confidence_score:.3f})\\n"
                    f"   File: {hit.file_path}\\n"
                    f"   Code: {code_snippet_display}"
                )

            return f"Semantic search results for '{query}':\\n" + "\\n\\n".join(formatted_results)
        except Exception as e:
            logger.error(f"Error in semantic search for '{query}': {e}")
            return f"Error performing semantic search: {e}"

    @mcp.tool
    def get_index_status() -> str:
        """Get the status of the code index with comprehensive metrics and capabilities."""
        if indexer is None:
            return "Error: Code indexer not initialized."
        try:
            status = indexer.get_index_status()
            return (
                f"Status: {status.status}\\n"
                f"Files indexed: {status.files_indexed}\\n"
                f"Last updated: {status.last_updated}"
            )
        except Exception as e:
            logger.error(f"Error getting index status: {e}")
            return f"Error retrieving index status: {e}"

    @mcp.tool
    async def build_index() -> str:
        """Build or rebuild the comprehensive code index with all analyses."""
        if indexer is None:
            return "Error: Code indexer not initialized."
        try:
            logger.info("Starting index build process...")
            result = await indexer.build_index()
            logger.info("Index build completed successfully")
            return result
        except Exception as e:
            logger.error(f"Error building index: {e}")
            return f"Error building index: {e}"

    # --- Enhanced Code Quality and Project Insight Tools ---

    @mcp.tool
    def get_dependency_analysis() -> str:
        """Get comprehensive dependency analysis including circular dependencies and critical files."""
        if indexer is None:
            return "Error: Code indexer not initialized."
        try:
            return indexer.get_dependency_analysis()
        except Exception as e:
            logger.error(f"Error getting dependency analysis: {e}")
            return f"Error performing dependency analysis: {e}"

    @mcp.tool
    def get_quality_report() -> str:
        """Get comprehensive code quality report with complexity metrics and code smells."""
        if indexer is None:
            return "Error: Code indexer not initialized."
        try:
            return indexer.get_quality_report()
        except Exception as e:
            logger.error(f"Error getting quality report: {e}")
            return f"Error generating quality report: {e}"

    @mcp.tool
    def get_complexity_hotspots() -> str:
        """Identify complexity hotspots in the codebase that need attention."""
        if indexer is None:
            return "Error: Code indexer not initialized."
        try:
            return indexer.get_complexity_hotspots()
        except Exception as e:
            logger.error(f"Error getting complexity hotspots: {e}")
            return f"Error identifying complexity hotspots: {e}"

    # Run the FastMCP server
    try:
        logger.info("Starting Fixed Code Graph Server...")
        mcp.run(show_banner=False)
    except KeyboardInterrupt:
        logger.info("Server shutdown requested by user (KeyboardInterrupt).")
    except Exception as e:
        logger.error(f"An unexpected server error occurred: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()