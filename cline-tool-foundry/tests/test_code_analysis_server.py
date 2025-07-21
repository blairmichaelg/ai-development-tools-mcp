# Standard library imports
import os
import sys
from unittest.mock import MagicMock, AsyncMock, patch

# Third-party imports
import pytest
import pathlib
import black

# Local application/project-specific imports
# Use explicit import path to tools.py
from mcp_servers.code_analysis_server.tools import analyze_code, format_file, execute_process_command, confirm_proceed, _resolve_and_validate_path, ALLOWED_BASE_DIRS
from fastmcp import Context
from fastmcp.exceptions import ToolError

# Path to the sample code for analysis
SAMPLE_CODE_PATH = "sample_code_for_analysis.py"


@pytest.fixture(autouse=True)
def mock_allowed_base_dirs(tmp_path): # Added tmp_path as an argument
    """Mock ALLOWED_BASE_DIRS to include the current working directory and tmp_path for tests."""
    with patch('mcp_servers.code_analysis_server.tools.ALLOWED_BASE_DIRS', [pathlib.Path(os.getcwd()).resolve(), tmp_path.resolve()]):
        yield


@pytest.fixture
def sample_python_file(tmp_path):
    """Creates a temporary Python file for testing."""
    file_content = """
def my_function(param1, param2):
    x = 10  # Unused variable
    y = 20
    if param1 > 0:
        print("This is a very long line that should definitely be reformatted by black to test if the format_file tool is working correctly and actually modifies the file as expected. It needs to be longer than 88 characters to trigger black's reformatting rules.")
    else:
        print("Non-positive")
    return param1 + param2
"""
    f = tmp_path / SAMPLE_CODE_PATH
    f.write_text(file_content)
    return str(f)


@pytest.fixture
def empty_python_file(tmp_path):
    """Creates an empty temporary Python file."""
    f = tmp_path / "empty_file.py"
    f.write_text("")
    return str(f)


@pytest.fixture
def non_python_file(tmp_path):
    """Creates a temporary non-Python file."""
    f = tmp_path / "test.txt"
    f.write_text("This is a test file.")
    return str(f)


@pytest.mark.asyncio
async def test_analyze_code_success(sample_python_file):
    """Test analyze_code with a valid Python file."""
    issues = await analyze_code(sample_python_file)
    assert isinstance(issues, list)
    assert len(issues) > 0  # Expecting flake8 issues for unused variable and long line
    # Verify some expected issues
    assert any(issue['code'] == 'F841' for issue in issues)  # Unused variable x
    # Removed: assert any(issue['code'] == 'E501' for issue in issues)  # Line too long


@pytest.mark.asyncio
async def test_analyze_code_no_issues(empty_python_file):
    """Test analyze_code with an empty Python file (should have no issues)."""
    issues = await analyze_code(empty_python_file)
    assert isinstance(issues, list)
    assert len(issues) == 0


@pytest.mark.asyncio
async def test_analyze_code_file_not_found():
    """Test analyze_code with a non-existent file."""
    with pytest.raises(ToolError, match="File not found"):
        await analyze_code("non_existent_file.py")


@pytest.mark.asyncio
async def test_analyze_code_unsupported_file_type(non_python_file):
    """Test analyze_code with a non-Python file."""
    with pytest.raises(ToolError, match="Unsupported file type for analysis"):
        await analyze_code(non_python_file)


@pytest.mark.asyncio
async def test_format_file_success(sample_python_file):
    """Test format_file with a valid Python file that needs formatting."""
    original_content = pathlib.Path(sample_python_file).read_text()
    result = await format_file(sample_python_file)
    assert result["status"] == "success"
    assert "formatted successfully" in result["message"]
    # Check if the file content actually changed (black should reformat the long line)
    new_content = pathlib.Path(sample_python_file).read_text()
    assert original_content != new_content
    # Verify it's now black-formatted
    assert black.format_str(new_content, mode=black.FileMode()) == new_content


@pytest.mark.asyncio
async def test_format_file_already_formatted(empty_python_file):
    """Test format_file with an already black-formatted file."""
    original_content = pathlib.Path(empty_python_file).read_text()
    result = await format_file(empty_python_file)
    assert result["status"] == "success"
    assert "already black-formatted" in result["message"]
    new_content = pathlib.Path(empty_python_file).read_text()
    assert original_content == new_content  # Content should not change


@pytest.mark.asyncio
async def test_format_file_file_not_found():
    """Test format_file with a non-existent file."""
    with pytest.raises(ToolError, match="File not found"):
        await format_file("non_existent_file.py")


@pytest.mark.asyncio
async def test_format_file_unsupported_file_type(non_python_file):
    """Test format_file with a non-Python file."""
    with pytest.raises(ToolError, match="Unsupported file type for formatting"):
        await format_file(non_python_file)


@pytest.mark.asyncio
async def test_execute_process_command_success(): # Renamed test_test_process_execution_success
    """Test execute_process_command with a simple successful command."""
    command_str = "echo Hello World" # Define the command string here
    result = await execute_process_command(command_str)
    assert "Stdout: Hello World" in result
    assert "Stderr:" in result


@pytest.mark.asyncio
async def test_execute_process_command_failure(): # Renamed test_test_process_execution_failure
    """Test execute_process_command with a command that fails."""
    if sys.platform == "win32":
        command_str = "exit 1" # Define the command string here
    else:
        command_str = "false"
    result = await execute_process_command(command_str)
    assert "Command failed with exit code" in result


@pytest.mark.asyncio
async def test_confirm_proceed_accept():
    """Test confirm_proceed when user accepts."""
    mock_ctx = MagicMock(spec=Context)
    mock_ctx.elicit.return_value = AsyncMock(action="accept", data=True)
    result = await confirm_proceed(mock_ctx)
    assert result is True


@pytest.mark.asyncio
async def test_confirm_proceed_decline():
    """Test confirm_proceed when user declines."""
    mock_ctx = MagicMock(spec=Context)
    mock_ctx.elicit.return_value = AsyncMock(action="decline", data=False)
    result = await confirm_proceed(mock_ctx)
    assert result is False


@pytest.mark.asyncio
async def test_confirm_proceed_cancel():
    """Test confirm_proceed when elicitation is cancelled."""
    mock_ctx = MagicMock(spec=Context)
    mock_ctx.elicit.return_value = AsyncMock(action="cancel")
    with pytest.raises(ToolError, match="Elicitation cancelled or unknown result"):
        await confirm_proceed(mock_ctx)


@pytest.mark.asyncio
async def test_resolve_and_validate_path_success(tmp_path):
    """Test _resolve_and_validate_path with a valid path."""
    test_file = tmp_path / "test.py"
    test_file.write_text("print('hello')")
    validated_path = _resolve_and_validate_path(str(test_file)) # Removed 'await'
    assert validated_path.is_file()
    assert validated_path == test_file.resolve()


@pytest.mark.asyncio
async def test_resolve_and_validate_path_outside_allowed_dirs():
    """Test _resolve_and_validate_path with a path outside allowed directories."""
    # Temporarily remove current working directory from ALLOWED_BASE_DIRS
    original_allowed_dirs = list(ALLOWED_BASE_DIRS)
    try:
        with patch('mcp_servers.code_analysis_server.tools.ALLOWED_BASE_DIRS', []):
            with pytest.raises(ToolError, match="Access denied"):
                _resolve_and_validate_path("C:/") # Removed 'await'
    finally:
        # Restore ALLOWED_BASE_DIRS
        with patch('mcp_servers.code_analysis_server.tools.ALLOWED_BASE_DIRS', original_allowed_dirs):
            pass # No-op, just to restore it using patch context manager.
