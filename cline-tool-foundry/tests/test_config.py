"""Tests for the config module."""
from unittest.mock import patch, mock_open
import pytest

from utils.config import load_config, get_project_context_path


def test_load_config_file_not_found():
    """Tests that SystemExit is called when the config file is not found."""
    with patch("builtins.open", side_effect=FileNotFoundError), \
         pytest.raises(SystemExit):
        load_config()


def test_load_config_json_decode_error():
    """Tests that SystemExit is called when the config file is malformed."""
    with patch("builtins.open", mock_open(read_data="invalid json")), \
         pytest.raises(SystemExit):
        load_config()


def test_get_project_context_path_not_set():
    """Tests that get_project_context_path returns None when the path is not set."""
    with patch("utils.config.get", return_value=None):
        assert get_project_context_path() is None
