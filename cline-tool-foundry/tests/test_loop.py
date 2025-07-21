"""Tests for the main critique and refine loop."""
import asyncio
import pytest
from unittest.mock import AsyncMock, patch

from core.loop import CritiqueRefineLoop, RunConfig, ModelCallError
from core.roles import TemplateNotFoundError


@pytest.fixture
def mock_run_config():
    """Provides a mock RunConfig for tests."""
    return RunConfig(
        generator_model="mock-generator",
        critic_model="mock-critic",
        refiner_model="mock-refiner",
        meta_critic_model="mock-meta-critic",
        fallback_model="mock-fallback",
        max_rounds=2,
        stop_threshold=10,
        log_file_path="mock_log.jsonl",
        redact_logs=False,
        full_config={},
        roles={"critic_template": "critic prompt", "refiner_template": "refiner prompt"},
        default_critic_role_prompt_file="general_critic.txt",
        multi_critic_roles=None,
        disable_meta_critic=False,
        dry_run=False,
    )


@pytest.mark.asyncio
@patch("core.loop.call_model", new_callable=AsyncMock)
@patch("core.loop.Logger")
async def test_run_loop_completes_max_rounds(mock_logger, mock_call_model, mock_run_config):
    """Tests that the loop runs for the maximum number of rounds."""
    mock_run_config.roles["meta_critic_template"] = "meta critic prompt"
    mock_call_model.side_effect = [
        "initial",
        "critique 1",
        {"actionable": True},
        "refined",
        "critique 2",
        {"actionable": True},
        "refined2",
    ]
    mock_run_config.max_rounds = 2

    loop = CritiqueRefineLoop(mock_run_config)
    final_output, _ = await loop.run(
        initial_user_prompt="prompt",
    )
    assert final_output == "refined2"
    assert mock_call_model.call_count == 7


@pytest.mark.asyncio
@patch("core.loop.call_model", new_callable=AsyncMock)
@patch("core.loop.Logger")
async def test_run_loop_stops_on_non_actionable_critique(mock_logger, mock_call_model, mock_run_config):
    """Tests that the loop stops when the critique is not actionable."""
    mock_run_config.roles["meta_critic_template"] = "meta critic prompt"
    mock_call_model.side_effect = ["initial", "critique", {"actionable": False}]
    loop = CritiqueRefineLoop(mock_run_config)
    final_output, _ = await loop.run(
        initial_user_prompt="prompt",
    )
    assert final_output == "initial"
    assert mock_call_model.call_count == 3


@pytest.mark.asyncio
@patch("core.loop.call_model", new_callable=AsyncMock)
@patch("core.loop.Logger")
async def test_run_loop_with_initial_content(mock_logger, mock_call_model, mock_run_config):
    """Tests the loop when initial content is provided."""
    mock_run_config.roles["meta_critic_template"] = "meta critic prompt"
    mock_call_model.side_effect = [
        "critique",
        {"actionable": True},
        "refined",
        "critique2",
        {"actionable": True},
        "refined2",
    ]
    mock_run_config.max_rounds = 2

    loop = CritiqueRefineLoop(mock_run_config)
    final_output, _ = await loop.run(
        initial_user_prompt="prompt",
        initial_content_for_review="initial content",
    )
    assert final_output == "refined2"
    assert mock_call_model.call_count == 6


@pytest.mark.asyncio
@patch("core.loop.call_model", new_callable=AsyncMock)
@patch("core.loop.Logger")
async def test_run_loop_dry_run(mock_logger, mock_call_model, mock_run_config):
    """Tests that a dry run does not call the model and returns a dry run response."""
    mock_run_config.roles["meta_critic_template"] = "meta critic prompt"
    mock_run_config.dry_run = True
    mock_run_config.max_rounds = 1
    mock_call_model.return_value = "DRY_RUN_RESPONSE"
    loop = CritiqueRefineLoop(mock_run_config)
    final_output, _ = await loop.run(
        initial_user_prompt="prompt",
    )
    assert "DRY_RUN_RESPONSE" in final_output
    assert mock_call_model.call_count == 3


@pytest.mark.asyncio
@patch("core.loop.load_role_template")
@patch("core.loop.call_model", new_callable=AsyncMock)
@patch("core.loop.Logger")
async def test_run_loop_multi_critic(mock_logger, mock_call_model, mock_load_role, mock_run_config):
    """Tests the multi-critic agent functionality."""
    mock_run_config.multi_critic_roles = ["logic_critic.txt", "style_critic.txt"]
    mock_run_config.max_rounds = 2
    mock_run_config.roles["meta_critic_template"] = "meta prompt"

    mock_load_role.side_effect = [
        "logic prompt", "style prompt",
        "logic prompt", "style prompt",
    ]
    mock_call_model.side_effect = [
        "initial",
        "logic critique",
        "style critique",
        {"actionable": True},
        "refined",
        "logic critique 2",
        "style critique 2",
        {"actionable": True},
        "refined2",
    ]
    
    loop = CritiqueRefineLoop(mock_run_config)
    final_output, _ = await loop.run(
        initial_user_prompt="prompt",
    )
    assert final_output == "refined2"
    # 1 generate + 2 * (2 critiques + 1 meta + 1 refine) = 9
    assert mock_call_model.call_count == 9


@pytest.mark.asyncio
@patch("core.loop.load_role_template")
@patch("core.loop.call_model", new_callable=AsyncMock)
@patch("core.loop.Logger")
async def test_run_loop_template_not_found(mock_logger, mock_call_model, mock_load_role, mock_run_config):
    """Tests that a TemplateNotFoundError is handled correctly."""
    mock_run_config.multi_critic_roles = ["non_existent.txt"]
    mock_load_role.side_effect = TemplateNotFoundError("File not found")
    with pytest.raises(TemplateNotFoundError):
        loop = CritiqueRefineLoop(mock_run_config)
        await loop.run(
            initial_user_prompt="prompt",
            initial_content_for_review="initial content"
        )


@pytest.mark.asyncio
@patch("core.loop.call_model", new_callable=AsyncMock)
@patch("core.loop.Logger")
async def test_run_loop_timeout(mock_logger, mock_call_model, mock_run_config):
    """Tests that a timeout is handled correctly."""
    mock_call_model.side_effect = asyncio.TimeoutError
    loop = CritiqueRefineLoop(mock_run_config)
    with pytest.raises(asyncio.TimeoutError):
        await loop.run(
            initial_user_prompt="prompt",
        )


@pytest.mark.asyncio
@patch("core.loop.call_model", new_callable=AsyncMock)
@patch("core.loop.Logger")
async def test_run_loop_no_critic_role(mock_logger, mock_call_model, mock_run_config):
    """Tests that a ValueError is raised when no critic role is specified."""
    mock_run_config.default_critic_role_prompt_file = None
    loop = CritiqueRefineLoop(mock_run_config)
    with pytest.raises(ValueError, match="No critic role specified in the configuration."):
        await loop.run(
            initial_user_prompt="prompt",
            initial_content_for_review="initial content"
        )


@pytest.mark.asyncio
@patch("core.loop.call_model", new_callable=AsyncMock)
@patch("core.loop.Logger")
async def test_get_meta_critique_no_template(mock_logger, mock_call_model, mock_run_config):
    """Tests that the meta critique returns True when no template is found."""
    mock_run_config.roles["meta_critic_template"] = None
    loop = CritiqueRefineLoop(mock_run_config)
    result = await loop._get_meta_critique("critique")
    assert result["actionable"] is True


@pytest.mark.asyncio
@patch("core.loop.call_model", new_callable=AsyncMock)
@patch("core.loop.Logger")
async def test_get_meta_critique_model_call_error(mock_logger, mock_call_model, mock_run_config):
    """Tests that the meta critique returns False when a ModelCallError occurs."""
    mock_run_config.roles["meta_critic_template"] = "meta critic prompt"
    mock_call_model.side_effect = ModelCallError
    loop = CritiqueRefineLoop(mock_run_config)
    result = await loop._get_meta_critique("critique")
    assert result["actionable"] is False
