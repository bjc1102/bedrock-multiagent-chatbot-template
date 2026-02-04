from functools import lru_cache
from pydantic_settings import BaseSettings


def _normalize_model_id(model_id: str) -> str:
    normalized = model_id.strip()

    if normalized.startswith("us."):
        normalized = normalized.removeprefix("us.")

    if normalized.startswith("anthropic.") and not normalized.startswith("global."):
        normalized = f"global.{normalized}"

    return normalized


class EstimateSettings(BaseSettings):
    # 파일 업로드
    max_file_size_mb: int = 10
    allowed_extensions: str = "xlsx,xls,pdf"

    # S3 스토리지
    s3_bucket: str = ""  # 환경변수 ESTIMATE_S3_BUCKET 설정 필요
    s3_prefix: str = "estimate"

    # 세션 관리
    session_ttl_hours: int = 2
    session_cleanup_interval_minutes: int = 30

    orchestration_model_id: str = "global.anthropic.claude-sonnet-4-5-20250929-v1:0"
    orchestration_model_region: str = "us-east-1"

    vl_model_id: str = "qwen.qwen3-vl-235b-a22b"
    vl_model_region: str = "us-east-1"

    # Pricing 재시도 설정 (지수 백오프)
    pricing_retry_max_attempts: int = 3
    pricing_retry_base_delay: float = 3.0
    pricing_retry_multiplier: float = 3.0

    # 기본값
    default_estimate_region: str = "ap-northeast-2"
    default_monthly_hours: int = 730

    class Config:
        env_prefix = "ESTIMATE_"
        env_file = ".env"
        extra = "ignore"

    @property
    def allowed_extensions_list(self) -> list[str]:
        return [ext.strip().lower() for ext in self.allowed_extensions.split(",")]


@lru_cache
def get_estimate_settings() -> EstimateSettings:
    return EstimateSettings()
