import logging
import sys
import os
from fastmcp import FastMCP
from mcp_servers.doc_validation_server.tools import validate_documentation, generate_docstrings

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
sys.stdout = os.fdopen(sys.stdout.fileno(), 'w', buffering=1)  # Line-buffered

mcp = FastMCP(
    name="doc-validation-server",
    version="1.0.0",
)

mcp.add_tool(mcp.tool()(validate_documentation))
mcp.add_tool(mcp.tool()(generate_docstrings))

if __name__ == "__main__":
    mcp.run()
