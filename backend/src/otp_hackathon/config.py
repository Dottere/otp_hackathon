from functools import lru_cache
from pathlib import PurePath
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


CONTAINER_ROOT: str = PurePath(__file__).root


class Settings(BaseSettings):
    # App
    env: Literal["dev", "prod"] = "dev"
    backend_port: int = 6969

    # database_url: str

    model_config = SettingsConfigDict(
        env_file=CONTAINER_ROOT + ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
