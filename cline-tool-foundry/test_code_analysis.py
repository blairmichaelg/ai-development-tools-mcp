import asyncio
from fastmcp import Client
import os
import logging

# Configure logging for the client to see server output
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


async def test_code_analysis():
    # This client will spawn and connect to the server specified by the file path.
    client = Client("mcp_servers/code_analysis/server.py")

    # Dummy files will be created and cleaned up by the server's tools, not the client test.
    # For now, we assume the server is running and we are just testing tool calls.
    # We will need some actual dummy files for the tools to operate on.
    dummy_file_path = "temp_test_file.py"
    with open(dummy_file_path, "w") as f:
        f.write("def test_func():\n    pass\n  x=1 # lint error\n")

    logger.info("--- Starting Tests for Code Analysis Server (Spawning Connection) ---")

    async with client:
        # Test lint_file
        logger.info(f"\n--- Testing lint_file with {dummy_file_path} (Code Analysis Server) ---")
        try:
            lint_result = await client.call_tool("lint_file", {"file_path": dummy_file_path})
            logger.info(f"Linting Result: {lint_result}")
            assert isinstance(lint_result, list) and len(lint_result) > 0, "lint_file should return a list with issues"
        except Exception as e:
            logger.error(f"Error testing lint_file: {e}")

        # Test format_file
        logger.info(f"\n--- Testing format_file with {dummy_file_path} (Code Analysis Server) ---")
        try:
            format_result = await client.call_tool("format_file", {"file_path": dummy_file_path})
            logger.info(f"Formatting Result: {format_result}")
            assert isinstance(format_result, dict) and "status" in format_result and "formatted" in format_result["status"].lower(), "format_file should indicate formatting"
        except Exception as e:
            logger.error(f"Error testing format_file: {e}")

        # Test check_complexity
        logger.info(f"\n--- Testing check_complexity with {dummy_file_path} (Code Analysis Server) ---")
        try:
            complexity_result = await client.call_tool("check_complexity", {"file_path": dummy_file_path})
            logger.info(f"Complexity Result: {complexity_result}")
            assert isinstance(complexity_result, list) and len(complexity_result) > 0, "check_complexity should return a list with complexity data"
            # Adjust assertion for expected complexity based on simple_func content
            assert any(item.get("complexity") == 2 for item in complexity_result), "Complexity of test_func should be 2"
        except Exception as e:
            logger.error(f"Error testing check_complexity: {e}")

    logger.info("\n--- Cleaning up dummy file ---")
    os.remove(dummy_file_path)
    logger.info("--- Tests Finished ---")

if __name__ == "__main__":
    asyncio.run(test_code_analysis())
