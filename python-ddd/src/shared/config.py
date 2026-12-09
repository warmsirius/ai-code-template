import os
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    YamlConfigSettingsSource,
)


def _current_env() -> str:
    """环境标识 APP_ENV：真实环境变量 > .env 文件 > 默认 dev。"""
    env = os.environ.get("APP_ENV")
    if not env and Path(".env").is_file():
        for line in Path(".env").read_text().splitlines():
            if line.startswith("APP_ENV="):
                env = line.partition("=")[2].strip()
                break
    return env or "dev"


_ENV = _current_env()


class Settings(BaseSettings):
    """配置优先级：真实环境变量 > .env > config/{APP_ENV}.yaml > 代码默认值。"""

    # APP_ENV 是环境选择器，不是 Settings 字段，extra="ignore" 放行
    model_config = SettingsConfigDict(
        env_prefix="APP_", env_file=".env", extra="ignore"
    )

    # 项目名走独立环境变量 PROJECT_NAME（不带 APP_ 前缀），也用于接口 URL 前缀
    project_name: str = Field(default="app-ddd", validation_alias="PROJECT_NAME")
    debug: bool = False
    log_level: str = "INFO"
    database_url: str = "postgresql+psycopg://localhost:5432/app_dev"
    # 跨域来源（3000: Next/CRA，5173: Vite）；环境变量用 JSON 数组覆盖
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://localhost:5173"]
    )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        # yaml 排在末段 = 优先级最低；只放非密配置，密钥永远走环境变量
        return (
            init_settings,
            env_settings,
            dotenv_settings,
            YamlConfigSettingsSource(settings_cls, yaml_file=f"config/{_ENV}.yaml"),
            file_secret_settings,
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
