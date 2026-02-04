"""모델 관련 API 엔드포인트.

사용 가능한 AI 모델 목록을 조회하는 API를 제공합니다.
AWS Bedrock에서 지원하는 Claude 모델 정보를 반환합니다.
"""

from fastapi import APIRouter
from pydantic import BaseModel, Field
from typing import Optional
import structlog

logger = structlog.get_logger()
router = APIRouter()


class ModelInfo(BaseModel):
    """AI 모델 정보.

    Attributes:
        id: AWS Bedrock 모델 ID.
        name: 모델 표시명.
        provider: 모델 제공업체.
        description: 모델 설명.
    """

    id: str = Field(
        description="AWS Bedrock 모델 ID",
        examples=["anthropic.claude-sonnet-4-20250514-v1:0"],
    )
    name: str = Field(
        description="모델 표시명",
        examples=["Claude Sonnet 4"],
    )
    provider: str = Field(
        description="모델 제공업체",
        examples=["Anthropic"],
    )
    description: Optional[str] = Field(
        default=None,
        description="모델 설명",
        examples=["고성능 범용 모델 (최신)"],
    )


# 사용 가능한 Bedrock 모델 목록
AVAILABLE_MODELS = [
    ModelInfo(
        id="anthropic.claude-sonnet-4-20250514-v1:0",
        name="Claude Sonnet 4",
        provider="Anthropic",
        description="고성능 범용 모델 (최신)",
    ),
    ModelInfo(
        id="anthropic.claude-3-5-sonnet-20241022-v2:0",
        name="Claude 3.5 Sonnet v2",
        provider="Anthropic",
        description="안정적인 범용 모델",
    ),
    ModelInfo(
        id="anthropic.claude-3-5-haiku-20241022-v1:0",
        name="Claude 3.5 Haiku",
        provider="Anthropic",
        description="빠른 응답, 비용 효율적",
    ),
]


@router.get(
    "/models",
    summary="모델 목록 조회",
    description="사용 가능한 AI 모델 목록을 조회합니다.",
    responses={
        200: {
            "description": "모델 목록",
            "content": {
                "application/json": {
                    "example": {
                        "models": [
                            {
                                "id": "anthropic.claude-sonnet-4-20250514-v1:0",
                                "name": "Claude Sonnet 4",
                                "provider": "Anthropic",
                                "description": "고성능 범용 모델 (최신)",
                            }
                        ]
                    }
                }
            },
        }
    },
)
async def list_models():
    """사용 가능한 모델 목록 반환."""
    return {"models": [model.model_dump() for model in AVAILABLE_MODELS]}


@router.get(
    "/models/{model_id}",
    summary="모델 정보 조회",
    description="특정 모델의 상세 정보를 조회합니다.",
    responses={
        200: {
            "description": "모델 정보",
            "content": {
                "application/json": {
                    "example": {
                        "id": "anthropic.claude-sonnet-4-20250514-v1:0",
                        "name": "Claude Sonnet 4",
                        "provider": "Anthropic",
                        "description": "고성능 범용 모델 (최신)",
                    }
                }
            },
        },
        404: {
            "description": "모델 없음",
            "content": {
                "application/json": {
                    "example": {"error": "Model not found"}
                }
            },
        },
    },
)
async def get_model(model_id: str):
    """특정 모델 정보 반환."""
    for model in AVAILABLE_MODELS:
        if model.id == model_id:
            return model.model_dump()
    return {"error": "Model not found"}
