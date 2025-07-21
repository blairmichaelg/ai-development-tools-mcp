"""
Tests for the --self-improve command.
"""
from unittest.mock import AsyncMock, patch
import pytest
from main import main, handle_self_improvement_run


@pytest.mark.asyncio
async def test_main_self_improve(mock_argparse, base_mock_args):
    """Tests the --self-improve command."""
    base_mock_args.self_improve = True
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    with patch("main.handle_self_improvement_run", new_callable=AsyncMock) as mock_handler:
        await main()
        mock_handler.assert_called_once()


@pytest.mark.asyncio
async def test_handle_self_improvement_run_dir_creation(mock_argparse, tmp_path, base_mock_args):
    """Tests that the self-improvement run creates the output directory."""
    base_mock_args.dry_run = False
    base_mock_args.self_improve_file = "some_file.py"
    base_mock_args.save_improvement = False
    base_mock_args.strategy = None # Ensure strategy is reset for this test
    mock_argparse.return_value.parse_args.return_value = base_mock_args
    with patch("main.SelfReviewTool", return_value=AsyncMock()), \
         patch("pathlib.Path.mkdir") as mock_mkdir:
        await handle_self_improvement_run(base_mock_args, {"self_improvement_files": ["core/loop.py"]})
        assert mock_mkdir.called
        # The run method on the mock_self_review_tool_instance is called inside SelfReviewTool()
        # So we need to ensure the mock_self_review_tool_instance.run was called
        # This is already handled by the patch in test_handle_self_review
        # For this test, we just confirm mkdir was called.
