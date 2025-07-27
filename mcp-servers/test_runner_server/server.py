#!/usr/bin/env python3
"""
Test Runner Server 2 - Advanced MCP Testing Server
A comprehensive, high-performance test runner with intelligent features for Claude Code.
"""

import asyncio
import sys
import os
from pathlib import Path
import logging

# Add current directory to Python path for module imports
current_dir = Path(__file__).parent.parent
sys.path.insert(0, str(current_dir))

from fastmcp import FastMCP
from test_runner_server.tools import (
    # Core test execution
    run_tests,
    discover_tests,
    
    # Analysis and profiling
    analyze_test_coverage,
    profile_test_performance,
    analyze_test_failures,
    
    # Watch mode and continuous testing
    start_watch_mode,
    stop_watch_mode,
    get_watch_status,
    force_test_run,
    
    # Cache management
    get_cache_statistics,
    clear_test_cache,
    
    # Server management
    get_server_configuration,
    update_server_configuration,
    get_server_status
)


def setup_logging():
    """Setup logging configuration."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('test-runner-server.log'),
            logging.StreamHandler()
        ]
    )


# Initialize FastMCP server (module-level for MCP compatibility)
mcp = FastMCP(name="test-runner")

# Register core test execution tools
mcp.tool()(run_tests)
mcp.tool()(discover_tests)

# Register analysis and profiling tools
mcp.tool()(analyze_test_coverage)
mcp.tool()(profile_test_performance)
mcp.tool()(analyze_test_failures)

# Register watch mode tools
mcp.tool()(start_watch_mode)
mcp.tool()(stop_watch_mode)
mcp.tool()(get_watch_status)
mcp.tool()(force_test_run)

# Register cache management tools
mcp.tool()(get_cache_statistics)
mcp.tool()(clear_test_cache)

# Register server management tools
mcp.tool()(get_server_configuration)
mcp.tool()(update_server_configuration)
mcp.tool()(get_server_status)


def main():
    """Initialize and run the Test Runner Server 2."""
    
    # Setup logging
    setup_logging()
    logger = logging.getLogger(__name__)
    
    logger.info("Starting Test Runner Server...")
    logger.info("Test Runner Server initialized with all tools registered")
    
    # Run the server
    try:
        mcp.run()
    except KeyboardInterrupt:
        logger.info("Test Runner Server shutting down...")
    except Exception as e:
        logger.error(f"Server error: {e}")
        raise


if __name__ == "__main__":
    main()