"""
Tests for the --inspect-log command and related log handling.
"""
import logging
from unittest.mock import AsyncMock, patch
import pytest
import json
from main import main, handle_inspect_log


@pytest.mark.asyncio
async def test_main_inspect_log(mock_argparse, base_mock_args):
    """Tests the --inspect-log command."""
    base_mock_args.inspect_log = "some_log.jsonl"
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    with patch("main.handle_inspect_log") as mock_handler:
        await main()
        mock_handler.assert_called_once_with("some_log.jsonl")


def test_handle_inspect_log(tmp_path, capsys):
    """Tests that handle_inspect_log correctly pretty-prints a JSONL file."""
    log_content = [
        {"timestamp": "2025-06-27T04:47:00", "message": "Log entry 1"},
        {"timestamp": "2025-06-27T04:48:00", "message": "Log entry 2"},
    ]
    log_file = tmp_path / "test.jsonl"
    with open(log_file, "w") as f:
        for entry in log_content:
            f.write(json.dumps(entry) + "\n")

    handle_inspect_log(str(log_file))
    captured = capsys.readouterr()
    
    assert "  \"timestamp\": \"2025-06-27T04:47:00\"," in captured.out
    assert "  \"message\": \"Log entry 1\"" in captured.out
    assert "  \"timestamp\": \"2025-06-27T04:48:00\"," in captured.out
    assert "  \"message\": \"Log entry 2\"" in captured.out


def test_handle_inspect_log_file_not_found(caplog):
    """Tests that a FileNotFoundError is handled correctly."""
    handle_inspect_log("non_existent_log.jsonl")
    assert "Log file not found" in caplog.text


def test_handle_inspect_log_invalid_json(tmp_path, capsys):
    """Tests that invalid JSON lines are handled correctly."""
    log_file = tmp_path / "invalid.jsonl"
    log_file.write_text("this is not json\n" + json.dumps({"a": 1}))
    
    handle_inspect_log(str(log_file))
    captured = capsys.readouterr()
    assert "Warning: Could not decode JSON from line" in captured.out
    assert "  \"a\": 1" in captured.out


def test_handle_inspect_log_io_error(caplog):
    """Tests that an IOError is handled correctly by handle_inspect_log."""
    with patch("builtins.open", side_effect=IOError("Cannot open")):
        handle_inspect_log("anyfile.jsonl")
        assert "Error reading log file anyfile.jsonl: Cannot open" in caplog.text
