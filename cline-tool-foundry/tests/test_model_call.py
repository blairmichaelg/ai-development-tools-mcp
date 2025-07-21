"""Tests for the model calling functionality."""
import pytest
from unittest.mock import AsyncMock, patch
from core.model_router import call_model, ModelAPIError


@pytest.fixture
def mock_config():
    """Provides a mock configuration for tests."""
    return {
        "default_model": "gemini-2.5-flash",
        "fallback_model": "gemini-2.5-pro",
    }


@pytest.mark.asyncio
@patch("core.model_router.call_gemini", new_callable=AsyncMock)
async def test_call_model_success(mock_call_gemini, mock_config):
    """Tests a successful model call."""
    mock_call_gemini.return_value = "Success"
    result = await call_model("test prompt", config=mock_config)
    assert result == "Success"
    mock_call_gemini.assert_called_once()


@pytest.mark.asyncio
@patch("core.model_router.call_gemini", new_callable=AsyncMock)
async def test_model_call_fallback(mock_call_gemini, mock_config):
    """
    Tests that call_model correctly falls back to the fallback model if the default fails.
    """
    mock_call_gemini.side_effect = [ModelAPIError("Primary failed"), "Fallback success"]
    result = await call_model("test prompt", config=mock_config)
    assert result == "Fallback success"
    assert mock_call_gemini.call_count == 2
    assert mock_call_gemini.call_args_list[0][0][1] == "gemini-2.5-flash"
    assert mock_call_gemini.call_args_list[1][0][1] == "gemini-2.5-pro"


@pytest.mark.asyncio
@patch("core.model_router.call_gemini", new_callable=AsyncMock)
async def test_model_call_fallback_fails(mock_call_gemini, mock_config):
    """
    Tests that call_model raises a ModelAPIError if the fallback model also fails.
    """
    mock_call_gemini.side_effect = [
        ModelAPIError("Primary failed"),
        ModelAPIError("Fallback failed"),
    ]
    with pytest.raises(ModelAPIError, match="Fallback model gemini-2.5-pro also failed."):
        await call_model("test prompt", config=mock_config)


@pytest.mark.asyncio
@patch("core.model_router.call_gemini", new_callable=AsyncMock)
async def test_unsupported_model(mock_call_gemini, mock_config):
    """
    Tests that call_model raises a ModelAPIError for an unsupported model by letting the call fail.
    """
    mock_call_gemini.side_effect = ModelAPIError("Gemini API call failed for unsupported-model")
    # This test now expects the actual call to fail inside call_gemini
    with pytest.raises(ModelAPIError, match="Fallback model gemini-2.5-pro also failed."):
        await call_model("test prompt", model_name="unsupported-model", config=mock_config)


@pytest.mark.asyncio
async def test_dry_run(mock_config):
    """
    Tests that call_model returns a dry run response when dry_run is True.
    """
    result = await call_model("test prompt", config=mock_config, dry_run=True)
    assert "DRY_RUN_RESPONSE" in result
    assert "gemini-2.5-flash" in result
