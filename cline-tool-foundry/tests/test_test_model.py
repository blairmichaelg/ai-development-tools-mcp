"""
Tests for the --test-model command.
"""
from unittest.mock import AsyncMock, patch
import pytest
from main import main


@pytest.mark.asyncio
async def test_main_test_model(mock_argparse, base_mock_args):
    """Tests the --test-model command."""
    base_mock_args.test_model = True
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    with patch("main.handle_test_model", new_callable=AsyncMock) as mock_handler:
        await main()
        mock_handler.assert_called_once()


@pytest.mark.asyncio
async def test_main_test_model_error(mock_argparse, caplog, base_mock_args):
    """Tests that an error is logged when testing the model fails."""
    base_mock_args.test_model = True
    mock_argparse.return_value.parse_args.return_value = base_mock_args

    with patch("main.handle_test_model", new_callable=AsyncMock) as mock_handler:
        mock_handler.side_effect = ValueError("Failed to test model")
        with pytest.raises(SystemExit):
            await main()
        assert "An error occurred: Failed to test model" in caplog.text


@pytest.mark.asyncio
async def test_handle_test_model_error(caplog):
    """Tests that an error is logged when testing the model fails."""
    from main import handle_test_model
    with patch("main.call_model", side_effect=IOError("Network Error")), \
         pytest.raises(SystemExit):
        await handle_test_model({})
    assert "Error testing model: Network Error" in caplog.text


@pytest.mark.asyncio
async def test_handle_test_model_success(capsys):
    """Tests that handle_test_model correctly prints the model response on success."""
    from main import handle_test_model
    with patch("main.call_model", return_value="Mocked Model Response"), \
         patch("main.fail_fast_for_missing_key"):  # Mock this to avoid SystemExit
        await handle_test_model({})
    captured = capsys.readouterr()
    assert "Testing model access..." in captured.out
    assert "Model Test Response: Mocked Model Response" in captured.out
