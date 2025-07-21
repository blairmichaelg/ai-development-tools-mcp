"""Tests for the main run_loop function."""
from unittest.mock import AsyncMock, patch

import pytest

from core.loop import CritiqueRefineLoop, RunConfig
from core.roles import TemplateNotFoundError


# Mock external dependencies
@pytest.fixture
def mock_dependencies():
    """Mocks the dependencies of the run_loop function."""
    with patch("core.loop.call_model", new_callable=AsyncMock) as mock_call_model, \
         patch("core.loop.load_role_template", autospec=True) as mock_load_role_template, \
         patch("core.loop.Logger", autospec=True) as mock_logger:
        mock_call_model.return_value = "Default mock response"
        yield mock_call_model, mock_load_role_template, mock_logger


@pytest.fixture
def basic_run_config(tmp_path):
    """Returns a basic RunConfig object for testing."""
    return RunConfig(
        generator_model="mock-gen-model",
        critic_model="mock-critic-model",
        refiner_model="mock-refiner-model",
        meta_critic_model="mock-meta-critic-model",
        fallback_model="mock-fallback-model",
        max_rounds=2,
        stop_threshold=50,
        log_file_path=str(tmp_path / "test_log.jsonl"),
        redact_logs=False,
        full_config={
            "generator_model": "mock-gen-model",
            "critic_model": "mock-critic-model",
            "refiner_model": "mock-refiner-model",
            "fallback_model": "mock-fallback-model",
            "max_rounds": 2,
            "supported": {
                "mock-gen-model": {},
                "mock-critic-model": {},
                "mock-refiner-model": {},
                "mock-fallback-model": {},
            }
        },
        roles={
            "critic_template": "Critic system prompt.",
            "refiner_template": "Refiner system prompt.",
        },
        default_critic_role_prompt_file="critic.txt",
        default_refiner_role_prompt_file="refiner.txt",
        multi_critic_roles=None,
        disable_meta_critic=False,
        dry_run=False,
    )


@pytest.mark.asyncio
async def test_run_loop_initial_generation(mock_dependencies, basic_run_config):
    """Tests the initial generation phase of the run_loop."""
    mock_call_model, _, _ = mock_dependencies
    mock_call_model.return_value = "Initial generated text."

    loop = CritiqueRefineLoop(basic_run_config)
    final_output, run_log = await loop.run(
        initial_user_prompt="Test prompt",
    )

    assert final_output == "Initial generated text."
    assert run_log["initial_generation"]["text"] == "Initial generated text."
    assert run_log["initial_generation"]["model_used"] == "mock-gen-model"


@pytest.mark.asyncio
async def test_run_loop_with_initial_content_for_review(mock_dependencies, basic_run_config):
    """Tests the run_loop with initial content for review."""
    mock_call_model, _, _ = mock_dependencies
    initial_content = "Content provided for review."
    basic_run_config.roles["meta_critic_template"] = "meta critic prompt"
    mock_call_model.side_effect = ["critique", {"actionable": False}]

    loop = CritiqueRefineLoop(basic_run_config)
    final_output, run_log = await loop.run(
        initial_user_prompt="N/A",
        initial_content_for_review=initial_content,
    )

    assert mock_call_model.call_count == 2
    assert final_output == initial_content
    assert run_log["initial_generation"]["text"] == "Content provided for review."
    assert run_log["initial_generation"]["model_used"] == "N/A (provided content for review)"


@pytest.mark.asyncio
async def test_run_loop_critique_refine_cycle(mock_dependencies, basic_run_config):
    """Tests the critique and refine cycle of the run_loop."""
    mock_call_model, _, _ = mock_dependencies
    basic_run_config.roles["meta_critic_template"] = "meta critic prompt"

    async def side_effect(*args, **kwargs):
        prompt = kwargs.get("prompt", "")
        if "User prompt" in prompt:
            return "Initial generated text."
        elif "Original text" in prompt:
            if "first critique" in prompt:
                return "Refined text 1."
            else:
                return "Refined text 2."
        elif "meta" in kwargs.get("role", ""):
            return {"actionable": True}
        else:
            if "Initial generated text" in prompt:
                return "This is the first critique, and it is definitely long enough to pass the threshold."
            else:
                return "This is the second critique, and it is also long enough to pass the threshold."

    mock_call_model.side_effect = side_effect

    loop = CritiqueRefineLoop(basic_run_config)
    final_output, run_log = await loop.run(
        initial_user_prompt="Test prompt",
    )

    assert final_output == "Refined text 2."
    assert len(run_log["critiques"]) == 2
    assert run_log["critiques"][0]["text"] == "This is the first critique, and it is definitely long enough to pass the threshold."
    assert run_log["refinements"][0]["text"] == "Refined text 1."
    assert run_log["reason_for_stopping"] == "Max rounds (2) reached."


@pytest.mark.asyncio
async def test_run_loop_stop_on_non_actionable(mock_dependencies, basic_run_config):
    """Tests that the run_loop stops when the critique is non-actionable."""
    mock_call_model, _, _ = mock_dependencies
    basic_run_config.roles["meta_critic_template"] = "meta critic prompt"

    async def side_effect(*args, **kwargs):
        prompt = kwargs.get("prompt", "")
        if "User prompt" in prompt:
            return "Initial generated text."
        elif "meta" in kwargs.get("role", ""):
            return {"actionable": False}
        else:
            return "Some critique."

    mock_call_model.side_effect = side_effect

    loop = CritiqueRefineLoop(basic_run_config)
    final_output, run_log = await loop.run(
        initial_user_prompt="Test prompt",
    )

    assert final_output == "Initial generated text."
    assert len(run_log["critiques"]) == 1
    assert "Non-actionable critique received" in run_log["reason_for_stopping"]


@pytest.mark.asyncio
async def test_run_loop_error_handling(mock_dependencies, basic_run_config):
    """Tests that the run_loop handles errors correctly."""
    mock_call_model, _, mock_logger = mock_dependencies
    mock_call_model.side_effect = Exception("Model API error")

    with pytest.raises(Exception, match="Model API error"):
        loop = CritiqueRefineLoop(basic_run_config)
        await loop.run(
            initial_user_prompt="Test prompt",
        )

    mock_logger.return_value.log_run.assert_called_once()
    logged_data = mock_logger.return_value.log_run.call_args[0][0]
    assert "Error during critique/refine loop: Model API error" in logged_data["reason_for_stopping"]
    assert logged_data["final_output"] == ""


@pytest.mark.asyncio
async def test_run_loop_template_not_found_error(mock_dependencies, basic_run_config):
    """
    Tests that the loop raises a TemplateNotFoundError if a template is not found.
    """
    _, mock_load_role_template, _ = mock_dependencies
    mock_load_role_template.side_effect = TemplateNotFoundError("Template not found")

    basic_run_config.multi_critic_roles = ["non_existent_role.txt"]

    with pytest.raises(TemplateNotFoundError, match="Template not found"):
        loop = CritiqueRefineLoop(basic_run_config)
        await loop.run(
            initial_user_prompt="Test prompt",
            initial_content_for_review="Some content",
        )
