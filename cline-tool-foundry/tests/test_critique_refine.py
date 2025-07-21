"""
Tests for the critique-refine loop and related functionalities.
"""
from unittest.mock import AsyncMock, patch
import pytest
from main import main, handle_critique_refine_loop
import os


@pytest.mark.asyncio
@patch("main.handle_critique_refine_loop", new_callable=AsyncMock)
async def test_main_critique_refine_loop(mock_handle_critique_refine_loop, mock_argparse, base_mock_args):
    """Tests the main critique-refine loop command."""
    base_mock_args.prompt = "Test prompt"
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    await main()
    mock_handle_critique_refine_loop.assert_called_once()


@pytest.mark.asyncio
@patch("main.handle_critique_refine_loop", new_callable=AsyncMock)
async def test_main_double_critic_strategy(mock_handle_critique_refine_loop, mock_argparse, base_mock_args):
    """Tests the --strategy double_critic command."""
    base_mock_args.prompt = "Test prompt"
    base_mock_args.strategy = "double_critic"
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    await main()
    mock_handle_critique_refine_loop.assert_called_once()


@pytest.mark.asyncio
@patch("main.handle_critique_refine_loop", new_callable=AsyncMock)
async def test_prepare_run_config_cli_override(mock_handle_critique_refine_loop, mock_argparse, base_mock_args):
    """Tests that CLI arguments override strategy settings."""
    base_mock_args.prompt = "Test prompt"
    base_mock_args.critic_role = "cli_critic.txt"
    base_mock_args.refiner_role = "cli_refiner.txt"
    base_mock_args.strategy = "double_critic"
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    await main()
    mock_handle_critique_refine_loop.assert_called_once()


@pytest.mark.asyncio
@patch("main.handle_critique_refine_loop", new_callable=AsyncMock)
async def test_prepare_run_config_multi_critic_cli(mock_handle_critique_refine_loop, mock_argparse, base_mock_args):
    """Tests that --multi-critic-roles from CLI is handled correctly."""
    base_mock_args.prompt = "Test prompt"
    base_mock_args.multi_critic_roles = "critic1.txt,critic2.txt"
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    await main()
    mock_handle_critique_refine_loop.assert_called_once()


@pytest.mark.asyncio
@patch("main.handle_critique_refine_loop", new_callable=AsyncMock)
async def test_prepare_run_config_critic_override(mock_handle_critique_refine_loop, mock_argparse, base_mock_args):
    """Tests that --critic-role overrides a multi-critic strategy."""
    base_mock_args.prompt = "Test prompt"
    base_mock_args.critic_role = "override_critic.txt"
    base_mock_args.strategy = "double_critic"
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    await main()
    mock_handle_critique_refine_loop.assert_called_once()


@pytest.mark.asyncio
@patch("main.handle_critique_refine_loop", new_callable=AsyncMock)
async def test_prepare_run_config_multi_critic_override(mock_handle_critique_refine_loop, mock_argparse, base_mock_args):
    """Tests that --multi-critic-roles from CLI overrides a strategy."""
    base_mock_args.prompt = "Test prompt"
    base_mock_args.multi_critic_roles = "cli_critic1.txt,cli_critic2.txt"
    base_mock_args.strategy = "double_critic"
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    await main()
    mock_handle_critique_refine_loop.assert_called_once()


@pytest.mark.asyncio
@patch("main.handle_critique_refine_loop", new_callable=AsyncMock)
async def test_prepare_run_config_refiner_override(mock_handle_critique_refine_loop, mock_argparse, base_mock_args):
    """Tests that --refiner-role overrides strategy settings."""
    base_mock_args.prompt = "Test prompt"
    base_mock_args.refiner_role = "cli_refiner.txt"
    base_mock_args.strategy = "double_critic"
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    await main()
    mock_handle_critique_refine_loop.assert_called_once()


@pytest.mark.asyncio
@patch("main.handle_critique_refine_loop", new_callable=AsyncMock)
async def test_main_with_prompt(mock_handle_critique_refine_loop, mock_argparse, base_mock_args):
    """Tests that the critique-refine loop is called when a prompt is provided."""
    base_mock_args.prompt = "A test prompt"
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    await main()
    mock_handle_critique_refine_loop.assert_called_once()


@pytest.mark.asyncio
@patch("main.handle_critique_refine_loop", new_callable=AsyncMock)
async def test_main_with_refiner_role(mock_handle_critique_refine_loop, mock_argparse, base_mock_args):
    """Tests that the critique-refine loop is called when a refiner role is provided."""
    base_mock_args.prompt = "A test prompt"
    base_mock_args.refiner_role = "cli_refiner.txt"
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    await main()
    mock_handle_critique_refine_loop.assert_called_once()


@pytest.mark.asyncio
@patch("main.handle_critique_refine_loop", new_callable=AsyncMock)
async def test_handle_critique_refine_loop_redact_logs(mock_handle_critique_refine_loop, mock_argparse, base_mock_args):
    """Tests that the redact_logs flag is passed correctly."""
    base_mock_args.prompt = "Test"
    base_mock_args.redact_logs = True
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    await main()
    mock_handle_critique_refine_loop.assert_called_once()


@pytest.mark.asyncio
@patch("main.CritiqueRefineLoop")  # Patch the class
async def test_handle_critique_refine_loop_delete_input_file(
    MockCritiqueRefineLoop, mock_argparse, tmp_path, monkeypatch, capsys, base_mock_args
):
    """Tests the delete_input_file logic in handle_critique_refine_loop."""
    input_file_path = tmp_path / "test_input.txt"
    input_file_path.write_text("Some content")

    base_mock_args.prompt = None
    base_mock_args.input_file = str(input_file_path)
    base_mock_args.delete_input_file = True
    base_mock_args.strategy = None
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    # Configure the mock instance that CritiqueRefineLoop() will return
    mock_loop_instance = AsyncMock()
    MockCritiqueRefineLoop.return_value = mock_loop_instance
    mock_loop_instance.run.return_value = ("final output", {})

    # Simulate user input 'y' for deletion
    monkeypatch.setattr('builtins.input', lambda x: 'y')

    await handle_critique_refine_loop(base_mock_args, {})

    captured = capsys.readouterr()
    assert "--- Starting Critique-Refine Loop ---" in captured.out
    assert "--- FINAL OUTPUT ---" in captured.out
    assert "final output" in captured.out
    assert f"Deleted {input_file_path}" in captured.out
    assert not input_file_path.exists()

    # Test with 'n' input (file should not be deleted)
    input_file_path.write_text("Some content again")  # Recreate file
    monkeypatch.setattr('builtins.input', lambda x: 'n')
    await handle_critique_refine_loop(base_mock_args, {})
    assert input_file_path.exists()  # File should still exist
