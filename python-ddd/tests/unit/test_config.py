import shared.config as config_mod
from shared.config import Settings


def test_dev_yaml_loaded_by_default() -> None:
    s = Settings()
    assert s.debug is True
    assert s.log_level == "DEBUG"


def test_yaml_selected_by_env(monkeypatch) -> None:
    monkeypatch.setattr(config_mod, "_ENV", "prod")
    s = Settings()
    assert s.debug is False
    assert s.log_level == "INFO"


def test_env_var_overrides_yaml(monkeypatch) -> None:
    monkeypatch.setenv("APP_LOG_LEVEL", "WARNING")
    s = Settings()
    assert s.log_level == "WARNING"
