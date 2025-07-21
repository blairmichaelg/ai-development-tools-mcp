import logging
import sys
import os
from fastmcp import FastMCP
from mcp_servers.semantic_refactor_server.tools import (
    find_unused_symbols,
    suggest_refactoring_pattern,
    generate_code_summary,
)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
sys.stdout = os.fdopen(sys.stdout.fileno(), 'w', buffering=1)  # Line-buffered

mcp = FastMCP(
    name="semantic-refactor-server",
    version="1.0.0",
)

mcp.add_tool(mcp.tool()(find_unused_symbols))
mcp.add_tool(mcp.tool()(suggest_refactoring_pattern))
mcp.add_tool(mcp.tool()(generate_code_summary))

if __name__ == "__main__":
    mcp.run()
