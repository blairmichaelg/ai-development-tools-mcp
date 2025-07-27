#!/usr/bin/env python3
"""
Simple Test Analysis Server
Just the useful AI-powered analysis tools, not a pytest replacement.
"""

import asyncio
import sys
import os
from pathlib import Path

# Add current directory to Python path
current_dir = Path(__file__).parent.parent
sys.path.insert(0, str(current_dir))

from fastmcp import FastMCP
from test_runner_server.simple_tools import (
    analyze_test_failures,
    smart_test_runner, 
    coverage_summary,
    quick_test_health_check
)

def main():
    """Run the simple test analysis server."""
    print("Starting Simple Test Analysis Server...")
    print("Provides AI-powered test failure analysis")
    print("Use pytest directly for running tests, this adds intelligence")
    
    # Initialize FastMCP server inside main()
    mcp = FastMCP(name="test-analysis")
    
    # Register the useful tools using proper decorator pattern
    mcp.tool()(analyze_test_failures)
    mcp.tool()(smart_test_runner)
    mcp.tool()(coverage_summary)
    mcp.tool()(quick_test_health_check)
    
    # Check tools registration
    import asyncio
    async def check_tools():
        tools = await mcp.get_tools()
        return len(tools)
    
    tool_count = asyncio.run(check_tools())
    print(f"Successfully registered {tool_count} tools")
    
    try:
        mcp.run()
    except KeyboardInterrupt:
        print("Test Analysis Server shutting down...")
    except Exception as e:
        print(f"Server error: {e}")
        raise


if __name__ == "__main__":
    main()