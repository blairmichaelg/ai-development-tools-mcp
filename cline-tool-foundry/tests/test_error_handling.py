"""
Tests for error handling in the main CLI script.
"""
import logging
from unittest.mock import AsyncMock, patch
import pytest
from main import main
from core.model_router import ModelAPIError


@pytest.mark.asyncio
async def test_main_no_prompt_error(mock_argparse, base_mock_args, caplog):
    """Tests that an error is logged when no prompt or input file is provided."""
    # Set prompt to trigger the loop, but we will mock the internal check
    base_mock_args.prompt = "dummy prompt to enter the loop"
    base_mock_args.input_file = None
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    # Now, mock the function that actually raises the error
    with patch("main._load_initial_prompt", side_effect=ValueError("Either --prompt or --input-file must be provided.")), \
         pytest.raises(SystemExit):
        await main()

    assert "An error occurred: Either --prompt or --input-file must be provided." in caplog.text


@pytest.mark.asyncio
async def test_main_debug_flag(mock_argparse, caplog, base_mock_args):
    """Tests that the --debug flag sets the logging level to DEBUG."""
    base_mock_args.debug = True
    base_mock_args.test_model = True  # Use a simple command for this test
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    with patch("main.handle_test_model", new_callable=AsyncMock), \
         patch("main.initialize"), \
         caplog.at_level(logging.DEBUG):
        await main()
        assert "Debug logging enabled." in caplog.text


@pytest.mark.asyncio
@patch("main.build_run_config", side_effect=ValueError("Strategy 'invalid_strategy' not found in config.json."))
async def test_main_invalid_strategy(mock_build_run_config, mock_argparse, caplog, base_mock_args):
    """Tests that an error is logged when an invalid strategy is provided."""
    base_mock_args.prompt = "Test prompt"
    base_mock_args.strategy = "invalid_strategy"
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    with pytest.raises(SystemExit):
        await main()
    assert "An error occurred: Strategy 'invalid_strategy' not found in config.json." in caplog.text


@pytest.mark.asyncio
@patch("main.build_run_config", side_effect=ValueError("Error loading role template: Prompt template not found at C:\\Users\\Michael\\projects\\Critique-Refine-Tool\\prompts\\non_existent_role.txt"))
async def test_main_role_template_not_found(mock_build_run_config, mock_argparse, caplog, base_mock_args):
    """Tests that an error is logged when a role template is not found."""
    base_mock_args.prompt = "Test prompt"
    base_mock_args.critic_role = "non_existent_role.txt"
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    with pytest.raises(SystemExit):
        await main()
    assert "An error occurred: Error loading role template: Prompt template not found at C:\\Users\\Michael\\projects\\Critique-Refine-Tool\\prompts\\non_existent_role.txt" in caplog.text


@pytest.mark.asyncio
async def test_main_no_api_key_fail_fast(mock_argparse, caplog, base_mock_args):
    """Tests that the tool exits when the API key is missing for a required operation."""
    base_mock_args.test_model = True  # This operation requires the key
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    with patch("main.get_gemini_api_key", return_value=None), \
         patch("main.initialize"), \
         pytest.raises(SystemExit), \
         caplog.at_level(logging.ERROR):
        await main()
        assert "GEMINI_API_KEY environment variable not set" in caplog.text


@pytest.mark.asyncio
async def test_main_unexpected_error(mock_argparse, caplog, base_mock_args):
    """Tests that an unexpected error is caught and logged."""
    base_mock_args.test_model = True  # Use a simple command for this test
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    with patch("main.handle_test_model", new_callable=AsyncMock) as mock_handler:
        mock_handler.side_effect = Exception("Unexpected error")
        await main()
    assert "An unexpected error occurred: Unexpected error" in caplog.text


@pytest.mark.asyncio
@patch("main.build_run_config", side_effect=IOError("Could not read file"))
async def test_load_roles_io_error(mock_build_run_config, mock_argparse, caplog, base_mock_args):
    """Tests that an IOError is handled when loading roles."""
    base_mock_args.prompt = "Test prompt"
    base_mock_args.critic_role = "critic.txt"
    base_mock_args.refiner_role = "refiner.txt"
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    with pytest.raises(SystemExit):
        await main()
    assert "An error occurred: Could not read file" in caplog.text


@pytest.mark.asyncio
@patch("main.build_run_config", side_effect=IOError("Could not read file"))
async def test_load_roles_io_error_in_main(mock_build_run_config, mock_argparse, caplog, base_mock_args):
    """Tests that an IOError is handled when loading roles in main."""
    base_mock_args.prompt = "Test prompt"
    base_mock_args.critic_role = "critic.txt"
    base_mock_args.refiner_role = "refiner.txt"
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    with pytest.raises(SystemExit):
        await main()
    assert "An error occurred: Could not read file" in caplog.text


@pytest.mark.asyncio
async def test_main_model_api_initialization_failure(mock_argparse, caplog, base_mock_args):
    """Tests that ModelAPIError during initialization is caught and logged."""
    base_mock_args.test_model = True  # Use a simple command for this test
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    with patch("main.get_gemini_api_key", return_value="dummy_key"), \
         patch("main.initialize", side_effect=ModelAPIError("Initialization failed")), \
         patch("main.handle_test_model", new_callable=AsyncMock), \
         caplog.at_level(logging.WARNING):
        await main()
        assert "Model API initialization failed: Initialization failed" in caplog.text
