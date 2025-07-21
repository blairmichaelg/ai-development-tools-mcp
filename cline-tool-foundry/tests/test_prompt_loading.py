"""
Tests for initial prompt loading functionalities.
"""
from unittest.mock import AsyncMock, patch
import pytest
from main import main, _load_initial_prompt


@pytest.mark.asyncio
async def test_load_initial_prompt_no_args(mock_argparse, base_mock_args):
    """Tests that a ValueError is raised when neither --prompt nor --input-file is provided."""
    base_mock_args.prompt = None
    base_mock_args.input_file = None
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    with pytest.raises(ValueError, match="Either --prompt or --input-file must be provided."):
        await _load_initial_prompt(base_mock_args)


@pytest.mark.asyncio
async def test_load_initial_prompt_from_json_file_with_task(tmp_path, base_mock_args):
    """Tests loading the initial prompt from a JSON file with a 'task' field."""
    json_content = '{"task": "This is a test task from JSON."}'
    json_file = tmp_path / "prompt.json"
    json_file.write_text(json_content)

    base_mock_args.prompt = None
    base_mock_args.input_file = str(json_file)
    result = await _load_initial_prompt(base_mock_args)
    assert result == "This is a test task from JSON."


@pytest.mark.asyncio
async def test_load_initial_prompt_from_json_file_no_task(tmp_path, base_mock_args):
    """Tests loading the initial prompt from a JSON file without a 'task' field (should use raw content)."""
    json_content = '{"message": "This is a test message."}'
    json_file = tmp_path / "prompt_no_task.json"
    json_file.write_text(json_content)

    base_mock_args.prompt = None
    base_mock_args.input_file = str(json_file)
    result = await _load_initial_prompt(base_mock_args)
    assert result == json_content


@pytest.mark.asyncio
async def test_load_initial_prompt_from_malformed_json_file(tmp_path, base_mock_args):
    """Tests loading the initial prompt from a malformed JSON file (should use raw content)."""
    malformed_json_content = '{"task": "This is malformed JSON.'
    malformed_json_file = tmp_path / "malformed.json"
    malformed_json_file.write_text(malformed_json_content)

    base_mock_args.prompt = None
    base_mock_args.input_file = str(malformed_json_file)
    result = await _load_initial_prompt(base_mock_args)
    assert result == malformed_json_content


@pytest.mark.asyncio
async def test_load_initial_prompt_file_not_found(mock_argparse, caplog, base_mock_args):
    """Tests that a FileNotFoundError is handled when loading a prompt from a file."""
    base_mock_args.prompt = None
    base_mock_args.input_file = "non_existent_file.txt"
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    with patch("main.handle_critique_refine_loop", new_callable=AsyncMock) as mock_handler:
        mock_handler.side_effect = FileNotFoundError("Input file not found at non_existent_file.txt")
        with pytest.raises(SystemExit):
            await main()
        assert "An error occurred: Input file not found at non_existent_file.txt" in caplog.text


@pytest.mark.asyncio
@patch("main.handle_critique_refine_loop", new_callable=AsyncMock)
async def test_load_initial_prompt_from_file(mock_handle_critique_refine_loop, mock_argparse, tmp_path, base_mock_args):
    """Tests loading the initial prompt from a file."""
    prompt_content = "This is a test prompt from a file."
    prompt_file = tmp_path / "prompt.txt"
    prompt_file.write_text(prompt_content)

    base_mock_args.prompt = None
    base_mock_args.input_file = str(prompt_file)
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    await main()
    mock_handle_critique_refine_loop.assert_called_once()


@pytest.mark.asyncio
async def test_load_initial_prompt_io_error(mock_argparse, caplog, base_mock_args):
    """Tests that an IOError is handled when loading a prompt from a file."""
    base_mock_args.prompt = None
    base_mock_args.input_file = "some_file.txt"
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    with patch("builtins.open", side_effect=IOError("Could not read file")), \
         pytest.raises(SystemExit):
        await main()
    assert "An error occurred: Error reading input file some_file.txt: Could not read file" in caplog.text


@pytest.mark.asyncio
async def test_load_initial_prompt_io_error_in_main(mock_argparse, caplog, base_mock_args):
    """Tests that an IOError is handled when loading a prompt from a file."""
    base_mock_args.input_file = "file.txt"
    base_mock_args.prompt = None
    mock_argparse.return_value.parse_args.return_value = base_mock_args
    with patch("builtins.open", side_effect=IOError("Read Error")):
        with pytest.raises(IOError, match="Error reading input file file.txt: Read Error"):
            await _load_initial_prompt(base_mock_args)


@pytest.mark.asyncio
@patch("main.handle_critique_refine_loop", new_callable=AsyncMock)
async def test_load_initial_prompt_from_prompt(mock_handle_critique_refine_loop, mock_argparse, base_mock_args):
    """Tests loading the initial prompt from the --prompt argument."""
    base_mock_args.prompt = "This is a test prompt."
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    await main()
    mock_handle_critique_refine_loop.assert_called_once()
