"""SSE 스트리밍 이벤트 스키마 정의.

Chat API의 Server-Sent Events 응답에서 사용되는 이벤트 타입들을 정의합니다.
각 이벤트는 `type` 필드로 구분되며, 타입별로 다른 필드를 포함합니다.
"""

from pydantic import BaseModel, Field
from typing import Literal, Optional, Union
from enum import Enum


class EventType(str, Enum):
    """SSE 이벤트 타입."""

    THINKING = "thinking"
    TEXT = "text"
    TOOL_START = "tool_start"
    TOOL_INPUT = "tool_input"
    TOOL_RESULT = "tool_result"
    METADATA = "metadata"
    DONE = "done"
    ERROR = "error"


class ThinkingEvent(BaseModel):
    """모델의 사고 과정 이벤트.

    모델이 응답을 생성하기 전 내부적으로 수행하는 사고 과정을 스트리밍합니다.

    Attributes:
        type: 이벤트 타입 ("thinking").
        content: 사고 과정 텍스트.
    """

    type: Literal["thinking"] = Field(
        default="thinking",
        description="이벤트 타입",
    )
    content: str = Field(
        description="모델의 사고 과정 텍스트",
        examples=["사용자가 AWS Lambda에 대해 질문하고 있습니다. 서버리스 컴퓨팅에 대해 설명하겠습니다."],
    )


class TextEvent(BaseModel):
    """응답 텍스트 이벤트.

    모델이 생성하는 응답 텍스트를 점진적으로 스트리밍합니다.

    Attributes:
        type: 이벤트 타입 ("text").
        content: 응답 텍스트 청크.
    """

    type: Literal["text"] = Field(
        default="text",
        description="이벤트 타입",
    )
    content: str = Field(
        description="응답 텍스트의 일부분 (스트리밍)",
        examples=["AWS Lambda는 서버리스 컴퓨팅 서비스입니다."],
    )


class ToolStartEvent(BaseModel):
    """도구 호출 시작 이벤트.

    Agent가 외부 도구(MCP 서버 등)를 호출하기 시작할 때 발생합니다.

    Attributes:
        type: 이벤트 타입 ("tool_start").
        tool_name: 호출되는 도구 이름.
        tool_id: 도구 호출 고유 ID.
    """

    type: Literal["tool_start"] = Field(
        default="tool_start",
        description="이벤트 타입",
    )
    tool_name: str = Field(
        description="호출되는 도구 이름",
        examples=["search_documentation", "get_pricing"],
    )
    tool_id: str = Field(
        description="도구 호출 고유 식별자",
        examples=["call_abc123"],
    )


class ToolInputEvent(BaseModel):
    """도구 입력 이벤트.

    도구에 전달되는 입력 파라미터를 보여줍니다.

    Attributes:
        type: 이벤트 타입 ("tool_input").
        tool_name: 도구 이름.
        tool_id: 도구 호출 고유 ID.
        content: 도구 입력 (JSON 문자열).
    """

    type: Literal["tool_input"] = Field(
        default="tool_input",
        description="이벤트 타입",
    )
    tool_name: str = Field(
        description="도구 이름",
        examples=["search_documentation"],
    )
    tool_id: str = Field(
        description="도구 호출 고유 식별자",
        examples=["call_abc123"],
    )
    content: str = Field(
        description="도구 입력 파라미터 (JSON 문자열)",
        examples=['{"search_phrase": "Lambda 함수 생성", "topics": ["general"]}'],
    )


class ToolResultEvent(BaseModel):
    """도구 실행 결과 이벤트.

    도구 실행이 완료된 후 결과를 반환합니다.

    Attributes:
        type: 이벤트 타입 ("tool_result").
        tool_id: 도구 호출 고유 ID.
        content: 도구 실행 결과.
        result_count: 결과 항목 수 (검색 결과 등).
        status: 실행 상태 ("success" | "error").
    """

    type: Literal["tool_result"] = Field(
        default="tool_result",
        description="이벤트 타입",
    )
    tool_id: str = Field(
        description="도구 호출 고유 식별자",
        examples=["call_abc123"],
    )
    content: str = Field(
        description="도구 실행 결과",
        examples=["Lambda 함수 생성에 대한 문서 5건을 찾았습니다."],
    )
    result_count: Optional[int] = Field(
        default=None,
        description="결과 항목 수 (검색 결과 등)",
        examples=[5],
    )
    status: Literal["success", "error"] = Field(
        default="success",
        description="도구 실행 상태",
    )


class TokenUsage(BaseModel):
    """토큰 사용량.

    Attributes:
        input_tokens: 입력 토큰 수.
        output_tokens: 출력 토큰 수.
    """

    input_tokens: int = Field(
        description="입력 토큰 수",
        examples=[150],
    )
    output_tokens: int = Field(
        description="출력 토큰 수",
        examples=[420],
    )


class MetadataEvent(BaseModel):
    """메타데이터 이벤트.

    응답 완료 시 토큰 사용량 등의 메타 정보를 전달합니다.

    Attributes:
        type: 이벤트 타입 ("metadata").
        usage: 토큰 사용량 정보.
    """

    type: Literal["metadata"] = Field(
        default="metadata",
        description="이벤트 타입",
    )
    usage: TokenUsage = Field(
        description="토큰 사용량 정보",
    )


class DoneEvent(BaseModel):
    """스트림 완료 이벤트.

    SSE 스트림이 정상적으로 완료되었음을 알립니다.

    Attributes:
        type: 이벤트 타입 ("done").
    """

    type: Literal["done"] = Field(
        default="done",
        description="이벤트 타입",
    )


class ErrorEvent(BaseModel):
    """에러 이벤트.

    스트리밍 중 에러가 발생했을 때 전송됩니다.

    Attributes:
        type: 이벤트 타입 ("error").
        message: 에러 메시지.
    """

    type: Literal["error"] = Field(
        default="error",
        description="이벤트 타입",
    )
    message: str = Field(
        description="에러 메시지",
        examples=["모델 호출 중 오류가 발생했습니다."],
    )


# Union 타입으로 모든 이벤트를 표현
ChatStreamEvent = Union[
    ThinkingEvent,
    TextEvent,
    ToolStartEvent,
    ToolInputEvent,
    ToolResultEvent,
    MetadataEvent,
    DoneEvent,
    ErrorEvent,
]
