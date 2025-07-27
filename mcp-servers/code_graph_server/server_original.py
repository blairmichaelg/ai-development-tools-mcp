import os
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator
from fastmcp import FastMCP
from code_graph_server.tools import CodeIndexer

class CodeGraphService:
    """Manages the CodeIndexer instance and exposes its functionalities as MCP tools."""
    def __init__(self, indexer: CodeIndexer):
        self.indexer = indexer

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

    async def build_index(self):
        return self.indexer.build_index()

@asynccontextmanager
async def lifespan(mcp: FastMCP) -> AsyncIterator[CodeGraphService]:
    """Manages the lifecycle of the code graph service."""
    project_root = os.getcwd()
    indexer = CodeIndexer(project_root=project_root)
    service = CodeGraphService(indexer)
    yield service

mcp = FastMCP(name="code-graph-server", lifespan=lifespan)

@mcp.tool
async def get_symbol_definition(symbol: str, ctx) -> str:
    """Get the definition of a symbol"""
    service = ctx.request_context.lifespan_context
    return await service.get_symbol_definition(symbol)

@mcp.tool
async def find_references(symbol: str, ctx) -> str:
    """Find references to a symbol"""
    service = ctx.request_context.lifespan_context
    return await service.find_references(symbol)

@mcp.tool
async def get_call_graph(symbol: str, direction: str, ctx) -> str:
    """Get call graph for a symbol"""
    service = ctx.request_context.lifespan_context
    return await service.get_call_graph(symbol, direction)

@mcp.tool
async def get_class_hierarchy(class_name: str, ctx) -> str:
    """Get class hierarchy for a class"""
    service = ctx.request_context.lifespan_context
    return await service.get_class_hierarchy(class_name)

@mcp.tool
async def search_semantic(query: str, ctx) -> str:
    """Search for code semantically"""
    service = ctx.request_context.lifespan_context
    return await service.search_semantic(query)

@mcp.tool
async def get_index_status(ctx) -> str:
    """Get the status of the code index"""
    service = ctx.request_context.lifespan_context
    return await service.get_index_status()

@mcp.tool
async def build_index(ctx) -> str:
    """Build or rebuild the code index"""
    service = ctx.request_context.lifespan_context
    return await service.build_index()

if __name__ == "__main__":
    mcp.run()