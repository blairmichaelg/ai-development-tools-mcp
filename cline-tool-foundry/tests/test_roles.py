"""Tests for the roles module."""
import pytest
from unittest.mock import patch, mock_open, MagicMock
from pathlib import Path

from core.roles import load_role_template, TemplateNotFoundError


@pytest.fixture
def mock_project_root(tmp_path: Path) -> Path:
    """Creates a mock project structure."""
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    (project_dir / "main.py").touch()
    prompts_dir = project_dir / "prompts"
    prompts_dir.mkdir()
    (prompts_dir / "critic.txt").write_text("This is the critic role.", encoding="utf-8")
    return project_dir


def test_load_role_template_success(mock_project_root: Path):
    """Tests successful loading of a role template."""
    content = load_role_template("critic.txt", base_dir=mock_project_root)
    assert content == "This is the critic role."


def test_load_role_template_not_found(mock_project_root: Path):
    """Tests that TemplateNotFoundError is raised for a non-existent file."""
    with pytest.raises(TemplateNotFoundError):
        load_role_template("non_existent.txt", base_dir=mock_project_root)


def test_load_role_template_io_error(mock_project_root: Path):
    """Tests that IOError is raised on file read error."""
    m = mock_open()
    m.side_effect = IOError("File read error")
    with patch("builtins.open", m):
        with pytest.raises(IOError):
            load_role_template("critic.txt", base_dir=mock_project_root)


@patch("core.roles.Path")
def test_load_role_template_finds_root_automatically(MockPath):
    """Tests that the function can find the project root automatically."""
    load_role_template.cache_clear()

    # Create a mock for each path segment
    mock_file = MagicMock(spec=Path, name="file")
    mock_core = MagicMock(spec=Path, name="core")
    mock_src = MagicMock(spec=Path, name="src")
    mock_root = MagicMock(spec=Path, name="root")
    mock_slash = MagicMock(spec=Path, name="slash")

    # Set up the parent hierarchy
    mock_file.parent = mock_core
    mock_core.parent = mock_src
    mock_src.parent = mock_root
    mock_root.parent = mock_slash
    mock_slash.parent = mock_slash  # The loop termination condition

    # The initial call to Path(__file__).absolute() should return our mock_file
    mock_file.absolute.return_value = mock_file
    MockPath.return_value = mock_file

    # Mocks for final path construction
    mock_prompts_dir = MagicMock(spec=Path, name="prompts_dir")
    mock_template_file = MagicMock(spec=Path, name="template_file")

    # Configure all __truediv__ calls
    mock_file.__truediv__.return_value.exists.return_value = False
    mock_core.__truediv__.return_value.exists.return_value = False
    mock_src.__truediv__.return_value.exists.return_value = False
    
    def root_truediv_side_effect(child):
        if child == "main.py":
            # Return a mock that has an `exists` method returning True
            exists_mock = MagicMock()
            exists_mock.exists.return_value = True
            return exists_mock
        elif child == "prompts":
            return mock_prompts_dir
        return MagicMock()

    mock_root.__truediv__.side_effect = root_truediv_side_effect
    mock_prompts_dir.__truediv__.return_value = mock_template_file

    # Mock the open call
    m = mock_open(read_data="Mocked critic role.")
    with patch("builtins.open", m):
        content = load_role_template("critic.txt")
        assert content == "Mocked critic role."
        
        # Verify that the correct path was opened
        m.assert_called_once_with(mock_template_file, "r", encoding="utf-8")

    load_role_template.cache_clear()


@patch("core.roles.Path")
def test_load_role_template_raises_filenotfound_if_root_not_found(MockPath):
    """Tests that FileNotFoundError is raised if the project root cannot be found."""
    load_role_template.cache_clear()

    # Create a mock hierarchy where main.py is never found
    mock_file = MagicMock(spec=Path, name="file")
    mock_core = MagicMock(spec=Path, name="core")
    mock_src = MagicMock(spec=Path, name="src")
    mock_root = MagicMock(spec=Path, name="root")
    mock_slash = MagicMock(spec=Path, name="slash")

    # Set up the parent hierarchy
    mock_file.parent = mock_core
    mock_core.parent = mock_src
    mock_src.parent = mock_root
    mock_root.parent = mock_slash
    mock_slash.parent = mock_slash  # The loop termination condition

    # The initial call to Path(__file__).absolute() should return our mock_file
    mock_file.absolute.return_value = mock_file
    MockPath.return_value = mock_file

    # Ensure that exists() always returns False
    mock_file.__truediv__.return_value.exists.return_value = False
    mock_core.__truediv__.return_value.exists.return_value = False
    mock_src.__truediv__.return_value.exists.return_value = False
    mock_root.__truediv__.return_value.exists.return_value = False

    with pytest.raises(FileNotFoundError, match="Could not determine project root directory."):
        load_role_template("critic.txt")

    load_role_template.cache_clear()


def test_load_role_template_caching(mock_project_root: Path):
    """Tests that the LRU cache is working."""
    # Clear the cache before the test
    load_role_template.cache_clear()

    m = mock_open(read_data="This is the critic role.")
    with patch("builtins.open", m):
        # First call should open the file
        load_role_template("critic.txt", base_dir=mock_project_root)
        m.assert_called_once()

        # Second call should hit the cache and not open the file again
        load_role_template("critic.txt", base_dir=mock_project_root)
        m.assert_called_once()  # Still called only once

    # Clear the cache for other tests
    load_role_template.cache_clear()


def test_load_role_template_with_different_base_dir(tmp_path: Path):
    """Tests loading a role template from a different base directory."""
    prompts_dir = tmp_path / "prompts"
    prompts_dir.mkdir()
    (prompts_dir / "critic.txt").write_text("This is the critic role.", encoding="utf-8")
    content = load_role_template("critic.txt", base_dir=tmp_path)
    assert content == "This is the critic role."
