"""
Optimized code-graph server with performance improvements:
- SQLite caching with incremental updates
- Batch embedding processing  
- Parallel file processing
- Memory optimization
- Lazy model loading
"""

import os
import logging
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator
from fastmcp import FastMCP
from fastmcp.tools.tool import Tool
from mcp_servers.code_graph_server.tools_optimized import OptimizedCodeIndexer

logger = logging.getLogger(__name__)


class OptimizedCodeGraphService:
    """
    Optimized service managing the CodeIndexer with performance enhancements.
    """
    def __init__(self, indexer: OptimizedCodeIndexer):
        self.indexer = indexer
        logger.info(f"OptimizedCodeGraphService initialized for project: {indexer.project_root}")

    async def get_symbol_definition(self, symbol: str):
        """Get symbol definition with caching optimization."""
        return self.indexer.get_symbol_definition(symbol)

    async def find_references(self, symbol: str):
        """Find references with parallel processing optimization."""
        return self.indexer.find_references(symbol)

    async def get_call_graph(self, symbol: str, direction: str):
        """Get call graph with optimized generation."""
        return self.indexer.get_call_graph(symbol, direction)

    async def get_class_hierarchy(self, class_name: str):
        """Get class hierarchy with optimized processing."""
        return self.indexer.get_class_hierarchy(class_name)

    async def search_semantic(self, query: str, max_results: int = 10):
        """Semantic search with cached embeddings."""
        return self.indexer.search_semantic(query, max_results)

    async def get_index_status(self):
        """Get index status with optimization metrics."""
        return self.indexer.get_index_status()

    async def build_index(self):
        """Build index with incremental updates and parallel processing."""
        await self.indexer.build_index()
        return {"status": "completed", "message": "Index built successfully with optimizations"}

    async def get_performance_stats(self):
        """Get detailed performance statistics."""
        return self.indexer.get_performance_stats()

    async def force_full_reindex(self):
        """Force a complete reindex (bypassing incremental logic)."""
        # Clear cache modification times to force reindexing
        self.indexer.cache_manager.symbol_cache.file_mtimes.clear()
        self.indexer.cache_manager.symbol_cache._save_file_mtimes()
        
        await self.indexer.build_index()
        return {"status": "completed", "message": "Full reindex completed"}


@asynccontextmanager
async def optimized_app_lifespan(app: FastMCP) -> AsyncIterator[None]:
    """
    Optimized application lifecycle with enhanced performance.
    """
    logger.info("Optimized code graph server starting up...")
    
    project_root = os.getenv("MCP_CODE_GRAPH_PROJECT_ROOT", os.getcwd())
    cache_dir = os.getenv("MCP_CODE_GRAPH_CACHE_DIR", None)
    
    logger.info(f"Project root: {project_root}")
    logger.info(f"Cache directory: {cache_dir or 'default'}")
    
    # Initialize optimized indexer
    indexer = OptimizedCodeIndexer(project_root, cache_dir)
    service = OptimizedCodeGraphService(indexer)
    
    # Store service on app for access
    app.code_graph_service = service
    
    # Register all service methods as tools
    tools_to_register = [
        (service.get_symbol_definition, "Get symbol definition with caching"),
        (service.find_references, "Find symbol references with parallel processing"),
        (service.get_call_graph, "Generate call graph"),
        (service.get_class_hierarchy, "Generate class hierarchy"),
        (service.search_semantic, "Semantic search with cached embeddings"),
        (service.get_index_status, "Get indexing status and metrics"),
        (service.build_index, "Build/update index with incremental processing"),
        (service.get_performance_stats, "Get detailed performance statistics"),
        (service.force_full_reindex, "Force complete reindex")
    ]
    
    for tool_func, description in tools_to_register:
        try:
            tool = Tool.from_function(tool_func)
            if hasattr(tool, 'description') and description:
                tool.description = description
            app.add_tool(tool)
            logger.debug(f"Registered tool: {tool_func.__name__}")
        except Exception as e:
            logger.error(f"Failed to register tool {tool_func.__name__}: {e}")
    
    # Log initialization statistics
    try:
        stats = await service.get_performance_stats()
        logger.info(f"Initialization complete. Cache stats: {stats.get('cache_stats', {})}")
    except Exception as e:
        logger.warning(f"Failed to get initial stats: {e}")
    
    yield
    
    logger.info("Optimized code graph server shutting down...")
    await indexer.stop()


# Create optimized FastMCP instance
mcp_optimized = FastMCP(
    name="CodeGraphServerOptimized",
    lifespan=optimized_app_lifespan,
)


# Additional tool for cache management
@mcp_optimized.tool("cleanup_cache")
async def cleanup_cache(days_old: int = 30) -> dict:
    """Clean up old cache entries to free space."""
    try:
        service = mcp_optimized.code_graph_service
        cleanup_result = service.indexer.cache_manager.cleanup_all_caches(days_old)
        
        return {
            "status": "success",
            "message": f"Cache cleanup completed for entries older than {days_old} days",
            "cleanup_result": cleanup_result
        }
    except Exception as e:
        logger.error(f"Cache cleanup failed: {e}")
        return {
            "status": "error", 
            "message": f"Cache cleanup failed: {e}"
        }


@mcp_optimized.tool("get_cache_stats")
async def get_cache_stats() -> dict:
    """Get detailed cache statistics."""
    try:
        service = mcp_optimized.code_graph_service
        stats = service.indexer.cache_manager.get_combined_stats()
        
        return {
            "status": "success",
            "cache_statistics": stats
        }
    except Exception as e:
        logger.error(f"Failed to get cache stats: {e}")
        return {
            "status": "error",
            "message": f"Failed to get cache stats: {e}"
        }


if __name__ == "__main__":
    # Optimized logging configuration
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(),
            # Could add file handler for production
        ]
    )
    
    # Set specific log levels for performance
    logging.getLogger("sentence_transformers").setLevel(logging.WARNING)
    logging.getLogger("torch").setLevel(logging.WARNING)
    
    logger.info("Starting optimized code graph server...")
    mcp_optimized.run(transport="stdio")