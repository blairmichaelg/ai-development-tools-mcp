import argparse
from unittest.mock import patch
import pytest
from utils.config import prepare_run_environment, get_config


@pytest.fixture(autouse=True)
def mock_load_role_template():
    with patch("utils.config.load_role_template") as mock:
        mock.return_value = "Mocked Template"
        yield mock


def test_prepare_run_environment_no_overrides():
    """Tests that the default configuration is loaded correctly."""
    args = {
        "strategy": None,
        "critic_role": None,
        "refiner_role": None,
        "multi_critic_roles": None,
    }
    run_env = prepare_run_environment(args)
    config = get_config()["critique_refine_config"]
    assert run_env["config"]["default_critic_role_prompt_file"] == config["default_critic_role"]
    assert run_env["config"]["default_refiner_role_prompt_file"] == config["default_refiner_role"]


def test_prepare_run_environment_with_strategy():
    """Tests that a strategy correctly overrides the default configuration."""
    args = {
        "strategy": "gentle",
        "critic_role": None,
        "refiner_role": None,
        "multi_critic_roles": None,
    }
    run_env = prepare_run_environment(args)
    from utils.config import get_strategies_config_all
    strategy_config = get_strategies_config_all()["gentle"]
    assert run_env["config"]["max_rounds"] == strategy_config["max_rounds"]


def test_prepare_run_environment_cli_overrides_strategy():
    """Tests that CLI arguments correctly override a strategy."""
    args = {
        "strategy": "gentle",
        "critic_role": "cli_critic.txt",
        "refiner_role": "cli_refiner.txt",
        "multi_critic_roles": None,
    }
    run_env = prepare_run_environment(args)
    assert run_env["config"]["default_critic_role_prompt_file"] == "cli_critic.txt"
    assert run_env["config"]["default_refiner_role_prompt_file"] == "cli_refiner.txt"


def test_prepare_run_environment_multi_critic_strategy():
    """Tests that a multi-critic strategy is correctly applied."""
    args = {
        "strategy": "double_critic",
        "critic_role": None,
        "refiner_role": None,
        "multi_critic_roles": None,
    }
    run_env = prepare_run_environment(args)
    assert "multi_critic_roles" in run_env["config"]
    assert "default_critic_role_prompt_file" not in run_env["config"]


def test_prepare_run_environment_multi_critic_cli_override():
    """Tests that a multi-critic CLI argument overrides a strategy."""
    args = {
        "strategy": "double_critic",
        "critic_role": None,
        "refiner_role": None,
        "multi_critic_roles": "cli_critic1.txt,cli_critic2.txt",
    }
    run_env = prepare_run_environment(args)
    assert run_env["config"]["multi_critic_roles"] == ["cli_critic1.txt", "cli_critic2.txt"]


def test_prepare_run_environment_invalid_strategy():
    """Tests that an invalid strategy raises a ValueError."""
    args = {
        "strategy": "invalid_strategy",
        "critic_role": None,
        "refiner_role": None,
        "multi_critic_roles": None,
    }
    with pytest.raises(ValueError, match="Strategy 'invalid_strategy' not found in strategies.yaml."):
        prepare_run_environment(args)


def test_prepare_run_environment_role_not_found():
    """Tests that a role not found raises a ValueError."""
    args = {
        "strategy": None,
        "critic_role": "non_existent_role.txt",
        "refiner_role": None,
        "multi_critic_roles": None,
    }
    with patch("utils.config.load_role_template", side_effect=FileNotFoundError("File not found")):
        with pytest.raises(ValueError, match="Error loading role template: File not found"):
            prepare_run_environment(args)


def test_get_project_context_path_not_found():
    """Tests that get_project_context_path returns None when the path is not in the config."""
    with patch("utils.config.get", return_value=None):
        from utils.config import get_project_context_path
        assert get_project_context_path() is None


def test_get_redaction_config():
    """Tests that the redaction config can be retrieved."""
    from utils.config import get_redaction_config
    with patch("utils.config.get") as mock_get:
        get_redaction_config()
        mock_get.assert_called_once_with("redaction_config", {})


def test_get_supported_models():
    """Tests that the supported models can be retrieved."""
    from utils.config import get_supported_models
    with patch("utils.config.get_model_config") as mock_get_model_config:
        mock_get_model_config.return_value = {"supported": {"model1": {}}}
        supported_models = get_supported_models()
        assert supported_models == {"model1": {}}


def test_get_default_generation_config():
    """Tests that the default generation config can be retrieved."""
    from utils.config import get_default_generation_config
    with patch("utils.config.get_model_config") as mock_get_model_config:
        mock_get_model_config.return_value = {"default_generation_config": {"temp": 1}}
        gen_config = get_default_generation_config()
        assert gen_config == {"temp": 1}


def test_load_config_file_not_found():
    """Tests that the system exits when the config file is not found."""
    from utils.config import load_config
    with pytest.raises(SystemExit):
        with patch("builtins.open", side_effect=FileNotFoundError):
            load_config()


def test_load_config_json_decode_error():
    """Tests that the system exits when the config file is malformed."""
    from utils.config import load_config
    import json
    with pytest.raises(SystemExit):
        with patch("builtins.open", side_effect=json.JSONDecodeError("msg", "doc", 0)):
            load_config()
