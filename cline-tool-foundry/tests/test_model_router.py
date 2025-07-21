"""Tests for the model router."""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold

from core.model_router import (
    call_model,
    _create_generation_config,
    call_gemini,
    initialize,
    ModelAPIError,
)


@pytest.fixture
def mock_full_config():
    """Provides a more complete mock configuration for tests."""
    return {
        "models": {
            "default_model": "models/gemini-2.5-flash",
            "fallback_model": "models/gemini-1.5-flash",
            "supported_models": {
                "models/gemini-2.5-flash": {},
                "models/gemini-1.5-flash": {},
            },
        },
        "generation_config": {},
        "safety_settings": [],
    }


@pytest.mark.asyncio
@patch("core.model_router.call_gemini", new_callable=AsyncMock)
@patch("utils.config.get_config")
async def test_call_model_uses_default(mock_get_config, mock_call_gemini, mock_full_config):
    """Tests that the default model is used when none is specified."""
    mock_get_config.return_value = mock_full_config
    mock_call_gemini.return_value = "Success"
    await call_model("test prompt")
    mock_call_gemini.assert_called_once()
    assert mock_call_gemini.call_args[0][1] == "models/gemini-2.5-flash"


@pytest.mark.asyncio
@patch("core.model_router.call_gemini", new_callable=AsyncMock)
@patch("utils.config.get_config")
async def test_call_model_uses_specified_model(mock_get_config, mock_call_gemini, mock_full_config):
    """Tests that a specified model overrides the default."""
    mock_get_config.return_value = mock_full_config
    mock_call_gemini.return_value = "Success"
    await call_model("test prompt", model_name="models/gemini-1.5-flash")
    mock_call_gemini.assert_called_once()
    assert mock_call_gemini.call_args[0][1] == "models/gemini-1.5-flash"


@pytest.mark.asyncio
@patch("core.model_router.call_gemini", new_callable=AsyncMock)
async def test_call_model_dry_run(mock_call_gemini, mock_full_config):
    """Tests that a dry run returns a specific message and does not call the model."""
    response = await call_model("test prompt", config=mock_full_config, dry_run=True)
    assert "DRY_RUN_RESPONSE" in response
    mock_call_gemini.assert_not_called()


@pytest.mark.asyncio
async def test_call_model_mock_response(mock_full_config):
    """Tests that a mock model call returns a specific message."""
    response = await call_model("test prompt", model_name="mock-model", config=mock_full_config)
    assert "MOCK_RESPONSE" in response


@pytest.mark.asyncio
@patch("core.model_router.call_gemini", new_callable=AsyncMock)
@patch("utils.config.get_config")
async def test_call_model_fallback(mock_get_config, mock_call_gemini, mock_full_config):
    """Tests the fallback mechanism when the primary model fails."""
    mock_get_config.return_value = mock_full_config
    mock_call_gemini.side_effect = [ModelAPIError("Primary failed"), "Fallback success"]
    response = await call_model("test prompt")
    assert response == "Fallback success"
    assert mock_call_gemini.call_count == 2
    assert mock_call_gemini.call_args_list[1][0][1] == "models/gemini-1.5-flash"


@pytest.mark.asyncio
@patch("core.model_router.call_gemini", new_callable=AsyncMock)
@patch("utils.config.get_config")
async def test_call_model_fallback_fails(mock_get_config, mock_call_gemini, mock_full_config):
    """Tests that an exception is raised when the fallback also fails."""
    mock_get_config.return_value = mock_full_config
    mock_call_gemini.side_effect = [
        ModelAPIError("Primary failed"),
        ModelAPIError("Fallback failed"),
    ]
    with pytest.raises(ModelAPIError, match="Fallback model models/gemini-1.5-flash also failed."):
        await call_model("test prompt")


@patch("core.model_router.genai.list_models")
def test_list_available_models(mock_list_models):
    """Tests that the available models can be listed from the API."""
    from core.model_router import initialize, list_available_models
    initialize("test_api_key")
    mock_list_models.return_value = [
        type("obj", (object,), {"name": "models/gemini-2.5-flash"}),
        type("obj", (object,), {"name": "models/gemini-1.5-flash"}),
    ]
    models = list_available_models()
    assert "models/gemini-2.5-flash" in models
    assert "models/gemini-1.5-flash" in models


@pytest.mark.asyncio
@patch("core.model_router.call_gemini", new_callable=AsyncMock)
@patch("utils.config.get_config")
async def test_call_model_uses_role_specific_model(mock_get_config, mock_call_gemini, mock_full_config):
    """Tests that a role-specific model is used when provided."""
    mock_full_config["roles"] = {"critic": {"model": "models/gemini-2.5-flash"}}
    mock_get_config.return_value = mock_full_config
    mock_call_gemini.return_value = "Success"
    await call_model("test prompt", role="critic")
    mock_call_gemini.assert_called_once()
    assert mock_call_gemini.call_args[0][1] == "models/gemini-2.5-flash"


@pytest.mark.asyncio
@patch("core.model_router.call_gemini", new_callable=AsyncMock)
@patch("utils.config.get_config")
async def test_no_fallback_model(mock_get_config, mock_call_gemini, mock_full_config):
    """Tests that an exception is raised when the primary model fails and no fallback is configured."""
    mock_full_config["models"]["fallback_model"] = None
    mock_get_config.return_value = mock_full_config
    mock_call_gemini.side_effect = ModelAPIError("Primary failed")
    with pytest.raises(ModelAPIError, match="Model models/gemini-2.5-flash failed and no distinct fallback is available."):
        await call_model("test prompt")


# Tests for _create_generation_config


def test_create_generation_config_full():
    """Tests creating a complete generation config."""
    config = {
        "temperature": 0.8,
        "max_output_tokens": 1024,
        "top_k": 30,
        "top_p": 0.9,
        "safety_settings": [
            {
                "category": "HARM_CATEGORY_DANGEROUS_CONTENT",
                "threshold": "BLOCK_ONLY_HIGH",
            }
        ],
    }
    result = _create_generation_config(config)
    assert isinstance(result["generation_config"], genai.GenerationConfig)
    assert result["generation_config"].temperature == 0.8
    assert result["generation_config"].max_output_tokens == 1024
    assert result["generation_config"].top_k == 30
    assert result["generation_config"].top_p == 0.9
    assert result["safety_settings"] is not None
    assert len(result["safety_settings"]) == 1
    assert result["safety_settings"][0]["category"] == HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT
    assert result["safety_settings"][0]["threshold"] == HarmBlockThreshold.BLOCK_ONLY_HIGH


def test_create_generation_config_empty():
    """Tests creating a config from an empty dictionary."""
    result = _create_generation_config({})
    assert result["generation_config"] is None
    assert result["safety_settings"] is None


def test_create_generation_config_none():
    """Tests creating a config from None."""
    result = _create_generation_config(None)
    assert result["generation_config"] is None
    assert result["safety_settings"] is None


def test_create_generation_config_invalid_safety_setting():
    """Tests that invalid safety settings are skipped."""
    config = {
        "safety_settings": [
            {"category": "INVALID_CATEGORY", "threshold": "BLOCK_ONLY_HIGH"},
            {
                "category": "HARM_CATEGORY_DANGEROUS_CONTENT",
                "threshold": "INVALID_THRESHOLD",
            },
            {"category": "HARM_CATEGORY_HARASSMENT"},  # Missing threshold
        ]
    }
    result = _create_generation_config(config)
    assert result["safety_settings"] is None


# Tests for call_gemini


@pytest.mark.asyncio
@patch("google.generativeai.GenerativeModel")
@patch("core.model_router.initialize")
async def test_call_gemini_success(mock_initialize, mock_generative_model):
    """Tests a successful call to the Gemini API."""
    # Mock the model and its response
    initialize("fake_api_key")
    mock_model_instance = AsyncMock()
    mock_response = MagicMock()
    mock_response.text = "Gemini success"
    mock_model_instance.generate_content_async.return_value = mock_response
    mock_generative_model.return_value = mock_model_instance

    # Set _is_initialized to True for the test
    with patch("core.model_router._is_initialized", True):
        response = await call_gemini("test prompt", "models/gemini-2.5-flash", "system prompt", {})
        assert response == "Gemini success"
        mock_generative_model.assert_called_once_with(
            model_name="models/gemini-2.5-flash",
            system_instruction="system prompt",
        )
        mock_model_instance.generate_content_async.assert_called_once()


@pytest.mark.asyncio
@patch("google.generativeai.GenerativeModel")
@patch("core.model_router.initialize")
async def test_call_gemini_api_failure(mock_initialize, mock_generative_model):
    """Tests that a Gemini API failure raises a ModelAPIError."""
    initialize("fake_api_key")
    mock_model_instance = AsyncMock()
    mock_model_instance.generate_content_async.side_effect = Exception("API Error")
    mock_generative_model.return_value = mock_model_instance

    with patch("core.model_router._is_initialized", True):
        with pytest.raises(ModelAPIError, match="An unexpected error occurred with model models/gemini-2.5-flash"):
            await call_gemini("test prompt", "models/gemini-2.5-flash")


# Test for call_model error handling


@pytest.mark.asyncio
@patch("utils.config.get_config")
async def test_call_model_no_model_configured(mock_get_config):
    """Tests that a ValueError is raised if no model is specified or configured."""
    mock_get_config.return_value = {
        "models": {"default_model": None},
        "generation_config": {},
    }
    with pytest.raises(ValueError, match="No model name provided or configured."):
        await call_model("test prompt")


@patch("core.model_router.genai.configure")
def test_initialize_failure(mock_configure):
    """Tests that a ModelAPIError is raised when initialization fails."""
    mock_configure.side_effect = Exception("Test Exception")
    with pytest.raises(ModelAPIError, match="Failed to configure Google Generative AI client: Test Exception"):
        initialize("test_api_key")


def test_initialize_no_api_key():
    """Tests that a ModelAPIError is raised when no API key is provided."""
    with pytest.raises(ModelAPIError, match="Google Gemini API key is required for initialization."):
        initialize("")
