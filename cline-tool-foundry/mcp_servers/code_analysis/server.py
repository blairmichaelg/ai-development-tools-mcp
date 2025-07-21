import logging
import sys
import os
from fastmcp import FastMCP
from mcp_servers.code_analysis.tools import (
    analyze_code,
    execute_process_command,
    format_file,
    confirm_proceed,
)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
sys.stdout = os.fdopen(sys.stdout.fileno(), 'w', buffering=1)  # Line-buffered

mcp = FastMCP(
    name="code-analysis-server",
    version="1.0.0",
)

mcp.add_tool(mcp.tool()(analyze_code))
mcp.add_tool(mcp.tool()(execute_process_command))
mcp.add_tool(mcp.tool()(format_file))
mcp.add_tool(mcp.tool()(confirm_proceed))


if __name__ == "__main__":
    mcp.run()