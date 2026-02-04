"""RFC 7807 Problem Details 에러 핸들러."""

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel
from typing import Optional


class ProblemDetails(BaseModel):
    """RFC 7807 Problem Details 응답 모델.

    Attributes:
        type: 에러 타입을 식별하는 URI.
        title: 에러의 간단한 제목.
        status: HTTP 상태 코드.
        detail: 에러에 대한 상세 설명.
        instance: 에러가 발생한 요청 경로.
    """

    type: str
    title: str
    status: int
    detail: str
    instance: Optional[str] = None


# 에러 타입 상수
ERROR_TYPES = {
    "validation": "/errors/validation-error",
    "file_validation": "/errors/file-validation-error",
    "session_not_found": "/errors/session-not-found",
    "session_incomplete": "/errors/session-incomplete",
    "internal": "/errors/internal-error",
}

BASE_URI = "https://api.bedrock-chat.example"


def create_problem_response(
    status: int,
    error_type: str,
    title: str,
    detail: str,
    instance: Optional[str] = None,
) -> JSONResponse:
    """RFC 7807 Problem Details 응답을 생성합니다.

    Args:
        status: HTTP 상태 코드.
        error_type: ERROR_TYPES의 키.
        title: 에러 제목.
        detail: 상세 에러 메시지.
        instance: 요청 경로 (선택).

    Returns:
        JSONResponse: Problem Details 형식의 응답.
    """
    type_uri = f"{BASE_URI}{ERROR_TYPES.get(error_type, '/errors/unknown')}"

    problem = ProblemDetails(
        type=type_uri,
        title=title,
        status=status,
        detail=detail,
        instance=instance,
    )

    return JSONResponse(
        status_code=status,
        content=problem.model_dump(exclude_none=True),
        media_type="application/problem+json",
    )


async def http_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """HTTPException을 RFC 7807 형식으로 변환합니다."""
    http_exc = exc if isinstance(exc, HTTPException) else HTTPException(status_code=500)
    detail = str(http_exc.detail) if http_exc.detail else "An error occurred"

    # 상태 코드별 에러 타입 매핑
    error_type_map = {
        400: "validation",
        404: "session_not_found",
        422: "validation",
        500: "internal",
    }

    error_type = error_type_map.get(http_exc.status_code, "internal")
    title_map = {
        400: "Bad Request",
        404: "Not Found",
        422: "Validation Error",
        500: "Internal Server Error",
    }

    return create_problem_response(
        status=http_exc.status_code,
        error_type=error_type,
        title=title_map.get(http_exc.status_code, "Error"),
        detail=detail,
        instance=str(request.url.path),
    )


async def validation_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """Pydantic 유효성 검증 에러를 RFC 7807 형식으로 변환합니다."""
    validation_exc = exc if isinstance(exc, RequestValidationError) else None
    errors = validation_exc.errors() if validation_exc else []
    detail_parts = []

    for error in errors:
        loc = " -> ".join(str(x) for x in error["loc"])
        msg = error["msg"]
        detail_parts.append(f"{loc}: {msg}")

    detail = "; ".join(detail_parts)

    return create_problem_response(
        status=422,
        error_type="validation",
        title="Validation Error",
        detail=detail,
        instance=str(request.url.path),
    )


async def generic_exception_handler(
    request: Request, _exc: Exception
) -> JSONResponse:
    """처리되지 않은 예외를 RFC 7807 형식으로 변환합니다."""
    return create_problem_response(
        status=500,
        error_type="internal",
        title="Internal Server Error",
        detail="서버 내부 오류가 발생했습니다.",
        instance=str(request.url.path),
    )


def register_error_handlers(app: FastAPI) -> None:
    """FastAPI 앱에 에러 핸들러를 등록합니다.

    Args:
        app: FastAPI 애플리케이션 인스턴스.
    """
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    # 프로덕션에서만 활성화 (개발 시 상세 에러 확인을 위해 주석 처리 가능)
    # app.add_exception_handler(Exception, generic_exception_handler)
