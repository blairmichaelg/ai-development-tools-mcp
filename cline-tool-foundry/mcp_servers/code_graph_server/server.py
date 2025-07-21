import os
import sys
import logging
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator
from fastmcp import FastMCP
from fastmcp.tools.tool import Tool
from mcp_servers.code_graph_server.tools import CodeIndexer

logger = logging.getLogger(__name__)


class CodeGraphService:
    """
    Manages the CodeIndexer instance and exposes its functionalities as MCP tools.
    """
    def __init__(self, indexer: CodeIndexer):
        self.indexer = indexer
        logger.info(f"CodeGraphService initialized with indexer for root: {indexer.project_root}")

    async def get_symbol_definition(self, symbol: str):
        return self.indexer.get_symbol_definition(symbol)

    async def find_references(self, symbol: str):
        return self.indexer.find_references(symbol)

    async def get_call_graph(self, symbol: str, direction: str):
        return self.indexer.get_call_graph(symbol, direction)

    async def get_class_hierarchy(self, class_name: str):
        return self.indexer.get_class_hierarchy(class_name)

    async def search_semantic(self, query: str):
        return self.indexer.search_semantic(query)

    async def get_index_status(self):
        return self.indexer.get_index_status()


@asynccontextmanager
async def app_lifespan(app: FastMCP) -> AsyncIterator[None]:
    """
    Manage application lifecycle.
    Initializes the CodeIndexer with a configurable project_root.
    """
    logger.info("Code graph server starting up.")
    
    project_root = os.getenv("MCP_CODE_GRAPH_PROJECT_ROOT", os.getcwd())
    logger.info(f"CodeIndexer project root set to: {project_root}")
    
    indexer = CodeIndexer(project_root)
    code_graph_service = CodeGraphService(indexer)
    
    # Store the service instance directly on the app object
    app.code_graph_service = code_graph_service
    
    # Register methods of the service instance as tools, using Tool.from_function()
    app.add_tool(Tool.from_function(code_graph_service.get_symbol_definition))
    app.add_tool(Tool.from_function(code_graph_service.find_references))
    app.add_tool(Tool.from_function(code_graph_service.get_call_graph))
    app.add_tool(Tool.from_function(code_graph_service.get_class_hierarchy))
    app.add_tool(Tool.from_function(code_graph_service.search_semantic))
    app.add_tool(Tool.from_function(code_graph_service.get_index_status))
    app.add_tool(Tool.from_function(code_graph_service.indexer.build_index)) # Register the new build_index tool
    
    yield
    logger.info("Code graph server shutting down.")
    await indexer.stop()


mcp = FastMCP(
    name="code-graph-server",
    lifespan=app_lifespan,
)

if __name__ == "__main__":
    sys.stdout = os.fdopen(sys.stdout.fileno(), 'w', buffering=1)  # Line-buffered
    mcp.run(transport="stdio")
