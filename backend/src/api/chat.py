"""채팅 API 엔드포인트.

AI 챗봇과의 대화를 처리하는 API를 제공합니다.
Server-Sent Events (SSE) 스트리밍을 통해 실시간 응답을 전달합니다.
"""

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
import structlog
import json

from src.llm.orchestration_agent import orchestration_agent

logger = structlog.get_logger()
router = APIRouter()


class ChatMessage(BaseModel):
    """대화 메시지."""

    role: str = Field(description="메시지 역할 (user, assistant)")
    content: str = Field(description="메시지 내용")


class ChatRequest(BaseModel):
    """채팅 요청 모델.

    Attributes:
        message: 사용자가 보내는 메시지.
        conversation_id: 대화 ID (파일 업로드 시 연결).
        history: 이전 대화 기록 (멀티턴 대화용).
    """

    message: str = Field(
        description="사용자 메시지",
        min_length=1,
        max_length=10000,
        examples=["AWS Lambda에 대해 설명해줘"],
    )
    conversation_id: str | None = Field(
        default=None,
        description="대화 ID (파일 업로드 시 연결)",
        examples=["550e8400-e29b-41d4-a716-446655440000"],
    )
    history: list[ChatMessage] | None = Field(
        default=None,
        description="이전 대화 기록 (멀티턴 대화용)",
    )


@router.post(
    "/chat",
    summary="AI 챗봇과 대화",
    description="""
AI 챗봇과 대화합니다. 응답은 Server-Sent Events (SSE) 스트리밍으로 전달됩니다.

**SSE 이벤트 타입:**
- `thinking`: 모델의 사고 과정
- `text`: 응답 텍스트 (점진적 스트리밍)
- `tool_start`: 도구 호출 시작
- `tool_input`: 도구 입력 파라미터
- `tool_result`: 도구 실행 결과
- `metadata`: 토큰 사용량 정보
- `done`: 스트림 완료
- `error`: 에러 발생
    """,
    response_description="SSE 스트리밍 응답",
    responses={
        200: {
            "description": "SSE 스트리밍 응답",
            "content": {"text/event-stream": {}},
        },
        500: {
            "description": "서버 에러",
            "content": {
                "application/problem+json": {
                    "example": {
                        "type": "https://api.bedrock-chat.example/errors/internal-error",
                        "title": "Internal Server Error",
                        "status": 500,
                        "detail": "모델 호출 중 오류가 발생했습니다.",
                        "instance": "/api/v1/chat",
                    }
                }
            },
        },
    },
)
async def chat(request: ChatRequest):
    logger.info(
        "Chat request received",
        conversation_id=request.conversation_id,
        history_length=len(request.history) if request.history else 0,
    )

    # 대화 기록을 텍스트로 변환
    history_text = None
    if request.history:
        history_parts = []
        for msg in request.history[-10:]:  # 최근 10개 메시지만
            role_label = "사용자" if msg.role == "user" else "AI"
            history_parts.append(f"{role_label}: {msg.content}")
        history_text = "\n".join(history_parts)

    async def generate():
        try:
            async for event in orchestration_agent.chat_stream(
                message=request.message,
                conversation_id=request.conversation_id,
                history=history_text,
            ):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

            yield f"data: {json.dumps({'type': 'done'})}\n\n"

        except Exception as e:
            logger.error("Chat error", error=str(e))
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )
