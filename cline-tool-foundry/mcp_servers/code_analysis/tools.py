import anyio
import json
import pathlib
import black
import sys
import subprocess
import logging
import os
from typing import List, Dict, Any
from black.parsing import InvalidInput

from fastmcp import Context
from fastmcp.exceptions import ToolError

# Configure logging for tools
logger = logging.getLogger(__name__)

# Define allowed base directories for security
# This should ideally be configurable by the user or derived from a safe context
ALLOWED_BASE_DIRS = [
    pathlib.Path(os.getcwd()).resolve(),  # Current working directory
    # Add other safe directories if necessary, e.g.,
    # pathlib.Path("C:/Users/Michael/projects/safe_zone").resolve()
]


def _resolve_and_validate_path(file_path: str) -> pathlib.Path:
    """
    Resolves a file path and validates that it is within an allowed base directory
    to prevent path traversal vulnerabilities.
    """
    logger.debug("Attempting to resolve and validate path: %s", file_path)
    logger.debug("ALLOWED_BASE_DIRS: %s", [str(p) for p in ALLOWED_BASE_DIRS])
    path = pathlib.Path(file_path).resolve()
    logger.debug("Resolved path: %s", path)
    for base_dir in ALLOWED_BASE_DIRS:
        try:
            path.relative_to(base_dir)
            return path
        except ValueError:
            continue
    raise ToolError("Access denied: Path '%s' is outside allowed directories." % file_path)


async def confirm_proceed(ctx: Context) -> bool:
    """
    Asks the user for confirmation to proceed.
    """
    logger.info("Eliciting confirmation from user.")
    result = await ctx.elicit(
        message="Do you want to proceed?",
        response_type=bool
    )
    if result.action == "accept":
        logger.info("User confirmed: %s", result.data)
        return result.data
    if result.action == "decline":
        logger.info("User declined.")
        return False
    logger.warning("Elicitation cancelled or unknown result.")
    raise ToolError("Elicitation cancelled or unknown result")


async def analyze_code(file_path: str) -> List[Dict[str, Any]]:
    """
    Analyzes a Python file using flake8 and returns the issues as a list of
    dictionaries.
    """
    path = _resolve_and_validate_path(file_path)
    if not path.is_file():
        raise ToolError("File not found: %s" % file_path)
    if path.suffix != '.py':
        raise ToolError("Unsupported file type for analysis: %s. Only Python files (.py) are supported." % file_path)

    try:
        command = [sys.executable, "-m", "flake8", "--format=json", str(path)]
        process = await anyio.run_process(command, check=False)
        stdout = process.stdout.decode().strip()
        stderr = process.stderr.decode().strip()

        if process.returncode != 0 and not stdout:
            raise ToolError(f"Flake8 failed with exit code {process.returncode}: {stderr}")

        if not stdout:
            return []

        data = json.loads(stdout)
        issues = []
        for p, entries in data.items():
            for item in entries:
                issues.append({
                    "file": p,
                    "line": item["line_number"],
                    "column": item["column_number"],
                    "code": item["code"],
                    "message": item["text"],
                })
        return issues
    except Exception as e:
        raise ToolError(f"An unexpected error occurred during analysis: {e}")


async def execute_process_command(command: str) -> str:
    """
    Executes a given command.
    """
    try:
        if sys.platform == "win32":
            full_command = ["cmd.exe", "/c", command]
        else:
            full_command = ["/bin/sh", "-c", command]

        process = await anyio.run_process(full_command, check=False)
        stdout = process.stdout.decode().strip()
        stderr = process.stderr.decode().strip()

        if process.returncode != 0:
            return f"Command failed with exit code {process.returncode}.\nStderr: {stderr}"
        return f"Stdout: {stdout}\nStderr: {stderr}"
    except Exception as e:
        raise ToolError(f"Error executing command: {e}")


async def format_file(file_path: str) -> Dict[str, str]:
    """
    Formats a Python file using black.
    """
    path = _resolve_and_validate_path(file_path)
    if not path.is_file():
        raise ToolError("File not found: %s" % file_path)
    if path.suffix != '.py':
        raise ToolError("Unsupported file type for formatting: %s. Only Python files (.py) are supported." % file_path)

    try:
        source = path.read_text()
        formatted_code = black.format_str(source, mode=black.FileMode())
        if source != formatted_code:
            path.write_text(formatted_code)
            return {"status": "success", "message": f"File {file_path} formatted successfully."}
        else:
            return {"status": "success", "message": f"File {file_path} is already black-formatted."}
    except InvalidInput as e:
        raise ToolError(f"Invalid Python code in {file_path}: {e}")
    except Exception as e:
        raise ToolError(f"Formatting failed for {file_path}: {e}")
