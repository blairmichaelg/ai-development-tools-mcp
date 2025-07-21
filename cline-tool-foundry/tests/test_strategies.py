import pytest
from unittest.mock import AsyncMock, patch
from core.loop import CritiqueRefineLoop
from core.config import RunConfig

@pytest.fixture
def mock_run_config():
    return RunConfig(
        generator_model="gemini-1.5-flash",
        critic_model="gemini-1.5-flash",
        refiner_model="gemini-1.5-flash",
        meta_critic_model="gemini-1.5-flash",
        fallback_model="gemini-1.5-flash",
        max_rounds=3,
        stop_threshold=50,
        log_file_path="test.log",
        redact_logs=False,
        full_config={},
        roles={},
        default_critic_role_prompt_file="general_critic.txt",
        default_refiner_role_prompt_file="refiner.txt",
        multi_critic_roles=None,
        disable_meta_critic=False,
        dry_run=True,
    )

@pytest.mark.asyncio
async def test_brainstormer_loop(mock_run_config):
    with patch("core.loop.call_model", new_callable=AsyncMock) as mock_call_model:
        mock_call_model.return_value = "brainstormed text"
        loop = CritiqueRefineLoop(mock_run_config, strategy="brainstorm_code")
        result = await loop._run_brainstormer_loop("initial text")
        assert result == "brainstormed text"
        assert mock_call_model.call_count == 3

@pytest.mark.asyncio
async def test_critique_with_strategy(mock_run_config):
    with patch("core.loop.call_model", new_callable=AsyncMock) as mock_call_model:
        mock_call_model.side_effect = ["critique1", "critique2"]
        loop = CritiqueRefineLoop(mock_run_config, strategy="self_improve")
        critique, _ = await loop._critique("test text", 1)
        assert critique == "critique1\n\ncritique2"
        assert mock_call_model.call_count == 2
