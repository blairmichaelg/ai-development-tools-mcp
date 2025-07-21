import pytest
import asyncio
import yaml
import json
from unittest.mock import AsyncMock, MagicMock, patch, mock_open
import logging

from core.loop import CritiqueRefineLoop
from core.model_router import ModelCallError
from core.roles import TemplateNotFoundError
from core.config import RunConfig
from utils.logger import Logger


@pytest.fixture
def mock_run_config():
    """Provides a mock RunConfig instance."""
    config = {
        "generator_model": "gemini-pro",
        "critic_model": "gemini-pro",
        "refiner_model": "gemini-pro",
        "meta_critic_model": "gemini-pro",
        "max_rounds": 2,
        "stop_threshold": 0, # Changed to int
        "default_critic_role_prompt_file": "general_critic.txt",
        "default_refiner_role_prompt_file": "refiner.txt",
        "multi_critic_roles": [],
        "disable_meta_critic": False,
        "api_keys": {"gemini-pro": "test_key"},
        "redaction_config": {
            "keys_to_redact": ["api_key"],
            "patterns_to_redact": []
        },
        "roles": {
            "meta_critic_template": "meta_critic_template_content",
            "refiner_template": "refiner_template_content",
        }
    }
    run_config = RunConfig(
        log_file_path="test_log.jsonl",
        redact_logs=False,
        full_config=config,
        generator_model="gemini-pro",
        critic_model="gemini-pro",
        refiner_model="gemini-pro",
        meta_critic_model="gemini-pro",
        max_rounds=2,
        stop_threshold=0, # Changed to int
        default_critic_role_prompt_file="general_critic.txt",
        default_refiner_role_prompt_file="refiner.txt",
        multi_critic_roles=[],
        disable_meta_critic=False,
        dry_run=False,
        fallback_model="", # Changed to empty string
        roles=config.get("roles", {}),
    )
    return run_config


@pytest.fixture
def critique_refine_loop(mock_run_config, mock_logger): # Added mock_logger dependency
    """Provides a CritiqueRefineLoop instance for testing."""
    loop_instance = CritiqueRefineLoop(mock_run_config)
    loop_instance.logger = mock_logger # Inject the mocked logger
    return loop_instance


@pytest.fixture(autouse=True)
def mock_call_model():
    """Mocks the call_model function."""
    with patch("core.loop.call_model", new_callable=AsyncMock) as mock:
        # Default return value for call_model to avoid TypeError when logging
        mock.return_value = "mocked model response"
        yield mock


@pytest.fixture(autouse=True)
def mock_load_role_template():
    """Mocks the load_role_template function."""
    with patch("core.loop.load_role_template") as mock:
        mock.return_value = "mock_template_content"
        yield mock


@pytest.fixture(autouse=True)
def mock_logger():
    """Provides a mock Logger instance with a mocked log_run method."""
    mock_instance = MagicMock()
    mock_instance.log_run = AsyncMock()
    return mock_instance


# Tests for _load_strategy
def test_load_strategy_success(critique_refine_loop, monkeypatch):
    """Tests successful loading of a strategy."""
    mock_yaml_content = """
strategies:
  test_strategy:
    roles: ["critic1", "critic2"]
    max_rounds: 3
    stop_threshold: 0.6
"""
    monkeypatch.setattr("builtins.open", mock_open(read_data=mock_yaml_content))
    monkeypatch.setattr("yaml.safe_load", lambda x: {
        "strategies": {
            "test_strategy": {
                "roles": ["critic1", "critic2"],
                "max_rounds": 3,
                "stop_threshold": 0.6
            }
        }
    })

    strategy = critique_refine_loop._load_strategy("test_strategy")
    assert strategy == {
        "roles": ["critic1", "critic2"],
        "max_rounds": 3,
        "stop_threshold": 0.6
    }
    strategy = critique_refine_loop._load_strategy("test_strategy")
    assert strategy == {
        "roles": ["critic1", "critic2"],
        "max_rounds": 3,
        "stop_threshold": 0.6
    }
    # Removed assertion against self.strategy as it's set during init

def test_load_strategy_file_not_found(critique_refine_loop, monkeypatch, caplog):
    """Tests loading a strategy when strategies.yaml is not found."""
    monkeypatch.setattr("builtins.open", mock_open(read_data=""))
    monkeypatch.setattr("yaml.safe_load", lambda x: {"strategies": {}})

    def mock_open_fail(*args, **kwargs):
        raise FileNotFoundError
    monkeypatch.setattr("builtins.open", mock_open_fail)

    with caplog.at_level(logging.ERROR):
        strategy = critique_refine_loop._load_strategy("non_existent_strategy")
        assert strategy is None
        assert "Could not load or parse strategies.yaml" in caplog.text


def test_load_strategy_malformed_yaml(critique_refine_loop, monkeypatch, caplog):
    """Tests loading a strategy when strategies.yaml is malformed."""
    malformed_yaml_content = """
strategies:
  test_strategy:
    roles: ["critic1"
"""
    monkeypatch.setattr("builtins.open", mock_open(read_data=malformed_yaml_content))
    monkeypatch.setattr("yaml.safe_load", MagicMock(side_effect=yaml.YAMLError("YAML Error"))) # Changed Exception to yaml.YAMLError

    with caplog.at_level(logging.ERROR):
        strategy = critique_refine_loop._load_strategy("test_strategy")
        assert strategy is None
        assert "Could not load or parse strategies.yaml" in caplog.text


def test_load_strategy_name_not_found(critique_refine_loop, monkeypatch):
    """Tests loading a strategy when the specified name is not found."""
    mock_yaml_content = """
strategies:
  another_strategy:
    roles: ["critic3"]
"""
    monkeypatch.setattr("builtins.open", mock_open(read_data=mock_yaml_content))
    monkeypatch.setattr("yaml.safe_load", lambda x: {
        "strategies": {
            "another_strategy": {
                "roles": ["critic3"]
            }
        }
    })

    strategy = critique_refine_loop._load_strategy("non_existent_strategy")
    assert strategy is None
    assert critique_refine_loop.strategy is None


# Tests for _get_critique error handling
@pytest.mark.asyncio
async def test_get_critique_model_call_error(critique_refine_loop, mock_call_model, caplog):
    """Tests _get_critique handling ModelCallError."""
    mock_call_model.side_effect = ModelCallError("API Limit Exceeded")
    with caplog.at_level(logging.ERROR):
        with pytest.raises(ModelCallError):
            await critique_refine_loop._get_critique("some text", "critic.txt")
        assert "ModelCallError generating critique from critic.txt: API Limit Exceeded" in caplog.text


@pytest.mark.asyncio
async def test_get_critique_template_not_found_error(critique_refine_loop, mock_load_role_template, caplog):
    """Tests _get_critique handling TemplateNotFoundError."""
    mock_load_role_template.side_effect = TemplateNotFoundError("Template not found")
    with caplog.at_level(logging.ERROR):
        with pytest.raises(TemplateNotFoundError):
            await critique_refine_loop._get_critique("some text", "non_existent.txt")
        assert "Unexpected error generating critique from non_existent.txt: Template not found" in caplog.text


@pytest.mark.asyncio
async def test_get_critique_general_exception(critique_refine_loop, mock_call_model, caplog):
    """Tests _get_critique handling general exceptions."""
    mock_call_model.side_effect = Exception("Unknown Error")
    with caplog.at_level(logging.ERROR):
        with pytest.raises(Exception):
            await critique_refine_loop._get_critique("some text", "critic.txt")
        assert "Unexpected error generating critique from critic.txt: Unknown Error" in caplog.text


# Tests for _run_critique_refine_loop error handling
@pytest.mark.asyncio
async def test_run_critique_refine_loop_template_not_found(critique_refine_loop, mock_load_role_template, caplog):
    """Tests _run_critique_refine_loop handling TemplateNotFoundError."""
    mock_load_role_template.side_effect = TemplateNotFoundError("Template not found")
    with caplog.at_level(logging.ERROR):
        with pytest.raises(TemplateNotFoundError):
            await critique_refine_loop._run_critique_refine_loop("initial text")
        assert "Template not found" in caplog.text # More general assertion


@pytest.mark.asyncio
async def test_run_critique_refine_loop_value_error(mock_run_config, caplog):
    """Tests _run_critique_refine_loop handling ValueError (e.g., no critic role)."""
    # Create a specific RunConfig for this test to ensure no critic roles are configured
    mock_run_config.default_critic_role_prompt_file = None
    mock_run_config.multi_critic_roles = []
    mock_run_config.strategy = None
    critique_refine_loop_instance = CritiqueRefineLoop(mock_run_config)

    with caplog.at_level(logging.ERROR):
        with pytest.raises(ValueError, match="No critic role specified in the configuration."):
            await critique_refine_loop_instance._run_critique_refine_loop("initial text")
        assert "Unexpected error during critique phase: No critic role specified in the configuration." in caplog.text


@pytest.mark.asyncio
async def test_run_critique_refine_loop_timeout_error(critique_refine_loop, mock_call_model, caplog):
    """Tests _run_critique_refine_loop handling asyncio.TimeoutError."""
    mock_call_model.side_effect = asyncio.TimeoutError("Critique timeout")
    with caplog.at_level(logging.ERROR):
        final_text = await critique_refine_loop._run_critique_refine_loop("initial text")
        assert final_text == "initial text"
        assert "Timeout in round 1" in critique_refine_loop.run_log["reason_for_stopping"]
        assert "Critique generation timed out." in caplog.text


# Tests for _get_meta_critique edge cases and error handling
@pytest.mark.asyncio
async def test_get_meta_critique_no_template(critique_refine_loop, caplog):
    """Tests _get_meta_critique when meta_critic_template is None."""
    critique_refine_loop.meta_critic_template = None
    with caplog.at_level(logging.WARNING):
        result = await critique_refine_loop._get_meta_critique("some critique")
        assert result == {"actionable": True}
        assert "Meta-critic template not found. Assuming critique is actionable." in caplog.text


@pytest.mark.asyncio
async def test_get_meta_critique_model_call_error(critique_refine_loop, mock_call_model, caplog):
    """Tests _get_meta_critique handling ModelCallError."""
    mock_call_model.side_effect = ModelCallError("Meta-critic API error")
    with caplog.at_level(logging.ERROR):
        result = await critique_refine_loop._get_meta_critique("some critique")
        assert result == {"actionable": False}
        assert "Error during meta-critique: Meta-critic API error" in caplog.text


@pytest.mark.asyncio
async def test_get_meta_critique_value_error(critique_refine_loop, mock_call_model, caplog):
    """Tests _get_meta_critique handling ValueError from unexpected response type."""
    mock_call_model.side_effect = ValueError("Unexpected response type") # Simulate specific ValueError
    with caplog.at_level(logging.ERROR):
        result = await critique_refine_loop._get_meta_critique("some critique")
        assert result == {"actionable": False}
        assert "Unexpected response type" in caplog.text
