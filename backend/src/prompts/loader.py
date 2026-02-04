"""프롬프트 YAML 로더."""

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml


@lru_cache
def load_prompts(prompts_path: Path | str) -> dict[str, Any]:
    """프롬프트 YAML 파일 로드."""
    path = Path(prompts_path)
    if not path.exists():
        raise FileNotFoundError(f"Prompts file not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def get_system_prompt(prompts: dict[str, Any], prompt_type: str = "default") -> str:
    """특정 타입의 시스템 프롬프트 반환."""
    if prompt_type not in prompts:
        raise KeyError(f"Unknown prompt type: {prompt_type}")

    return prompts[prompt_type].get("system", "")
