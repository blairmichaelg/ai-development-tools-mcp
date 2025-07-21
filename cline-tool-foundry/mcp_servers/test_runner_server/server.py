import logging
import sys
import os
from fastmcp import FastMCP
from mcp_servers.test_runner_server.tools import run_tests, get_coverage_data

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
sys.stdout = os.fdopen(sys.stdout.fileno(), 'w', buffering=1)  # Line-buffered

port = int(os.environ.get("FASTMCP_PORT", 8003))

mcp = FastMCP(
    name="test-runner-server",
    version="1.0.0",
    port=port,
)

mcp.add_tool(mcp.tool()(run_tests))
mcp.add_tool(mcp.tool()(get_coverage_data))

if __name__ == "__main__":
    mcp.run(transport="stdio")
