"""Tests for the logger utility."""
import json
from pathlib import Path
from unittest.mock import patch
from utils.logger import Logger

# Sample data for testing
TEST_LOG_ENTRY = {"user": "test", "action": "ran_test", "api_key": "ABC-123"}
KEYS_TO_REDACT = ["api_key"]

def test_logger_creates_log_file(tmp_path: Path):
    """Tests that the Logger creates the log file and its parent directory."""
    log_file = tmp_path / "logs" / "test.jsonl"
    assert not log_file.exists()
    Logger(str(log_file))
    assert log_file.parent.exists()

@patch("utils.logger._redact_dict_recursive")
def test_logger_does_not_redact_by_default(mock_redact, tmp_path: Path):
    """Tests that the logger does not redact data by default."""
    log_file = tmp_path / "test.jsonl"
    logger = Logger(str(log_file))
    logger.log_run(TEST_LOG_ENTRY)
    mock_redact.assert_not_called()
    with open(log_file, "r") as f:
        logged_data = json.loads(f.read())
        assert logged_data == TEST_LOG_ENTRY

def test_logger_redacts_when_enabled(tmp_path: Path):
    """Tests that the logger redacts data when redaction is enabled."""
    log_file = tmp_path / "test.jsonl"
    logger = Logger(
        str(log_file),
        redact=True,
        keys_to_redact=KEYS_TO_REDACT,
    )
    logger.log_run(TEST_LOG_ENTRY)
    with open(log_file, "r") as f:
        logged_data = json.loads(f.read())
        assert logged_data["user"] == "test"
        assert logged_data["api_key"] == "[REDACTED_API_KEY]"
