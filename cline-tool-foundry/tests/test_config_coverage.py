from unittest.mock import patch, mock_open
import yaml
from utils.config import load_strategies_config, prepare_run_environment


def test_load_strategies_config_file_not_found():
    """Test that an empty config is returned if the strategies file is not found."""
    with patch("pathlib.Path.exists", return_value=False):
        load_strategies_config()
        from utils.config import get_strategies_config_all
        assert get_strategies_config_all() == {}


def test_load_strategies_config_yaml_error():
    """Test that an empty config is returned if the strategies file is malformed."""
    with patch("pathlib.Path.exists", return_value=True), \
         patch("builtins.open", mock_open(read_data="invalid yaml")):
        with patch("yaml.safe_load", side_effect=yaml.YAMLError("YAML error")):
            load_strategies_config()
            from utils.config import get_strategies_config_all
            assert get_strategies_config_all() == {}


def test_prepare_run_environment_critic_overrides_multi_critic(caplog):
    """Test that a warning is logged when --critic-role overrides a multi-critic strategy."""
    run_args = {
        "strategy": "double_critic",
        "critic_role": "new_critic.txt"
    }
    with patch("utils.config.load_role_template", return_value=""):
        prepare_run_environment(run_args)
    assert "CLI argument --critic-role overrides multi-critic strategy." in caplog.text


def test_prepare_run_environment_multi_critic_overrides_default():
    """Test that multi_critic_roles overrides the default critic role."""
    run_args = {
        "multi_critic_roles": "critic1.txt,critic2.txt"
    }
    config = prepare_run_environment(run_args)
    assert "default_critic_role_prompt_file" not in config["config"]
    assert config["config"]["multi_critic_roles"] == ["critic1.txt", "critic2.txt"]


def test_dotenv_import_error():
    """Test that the application continues if python-dotenv is not installed."""
    with patch.dict("sys.modules", {"dotenv": None}):
        import utils.config
        assert utils.config is not None
