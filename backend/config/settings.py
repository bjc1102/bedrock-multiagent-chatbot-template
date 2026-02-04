"""애플리케이션 설정 - Pydantic Settings 기반."""

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """환경변수 기반 설정."""

    aws_region: str = "us-east-1"
    aws_profile: str | None = None

    default_model_id: str = "global.anthropic.claude-sonnet-4-5-20250929-v1:0"
    knowledge_base_id: str | None = None
    knowledge_base_region: str = "ap-northeast-1"  # KB가 위치한 리전

    port: int = 8000
    log_level: str = "INFO"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"

    @property
    def config_dir(self) -> Path:
        return Path(__file__).parent

    @property
    def prompts_path(self) -> Path:
        return self.config_dir / "prompts.yaml"

    @property
    def model_config_path(self) -> Path:
        return self.config_dir / "model_config.yaml"


@lru_cache
def get_settings() -> Settings:
    return Settings()
