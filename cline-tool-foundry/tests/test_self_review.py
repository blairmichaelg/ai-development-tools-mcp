"""
Tests for the --self-review command.
"""
from unittest.mock import AsyncMock, patch
import pytest
from main import main, handle_self_review


@pytest.mark.asyncio
async def test_main_self_review(mock_argparse, base_mock_args):
    """Tests the --self-review command."""
    base_mock_args.self_improve_file = "some_file.py"
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    with patch("main.handle_self_review", new_callable=AsyncMock) as mock_handler:
        await main()
        mock_handler.assert_called_once()


@pytest.mark.asyncio
@patch("main.SelfReviewTool")
async def test_handle_self_review(mock_self_review_tool, mock_argparse, base_mock_args):
    """Tests the handle_self_review function."""
    base_mock_args.self_improve_file = "some_file.py"
    base_mock_args.save_improvement = False
    base_mock_args.strategy = None
    base_mock_args.dry_run = False
    mock_argparse.return_value.parse_args.return_value = base_mock_args
    
    mock_self_review_tool_instance = AsyncMock()
    mock_self_review_tool.return_value = mock_self_review_tool_instance

    await handle_self_review(base_mock_args, {})
    mock_self_review_tool.assert_called_once_with(full_config={})
    mock_self_review_tool_instance.run.assert_called_once()
