"""재시도 유틸리티 - 지수 백오프."""

import asyncio
from functools import wraps
from typing import TypeVar, Callable, Awaitable, ParamSpec, cast
import structlog

logger = structlog.get_logger()

P = ParamSpec("P")
T = TypeVar("T")


class RetryError(Exception):
    """재시도 실패 오류."""

    pass


class ThrottlingError(RetryError):
    """Rate limit 초과."""

    pass


class ServiceUnavailableError(RetryError):
    """서비스 일시 불가."""

    pass


def exponential_backoff(
    max_attempts: int = 3,
    base_delay: float = 3.0,
    multiplier: float = 3.0,
    max_delay: float = 60.0,
    retryable_exceptions: tuple = (Exception,),
):
    """
    지수 백오프 데코레이터.

    재시도 간격: base_delay * (multiplier ** attempt)
    예: 3초 -> 9초 -> 27초

    Args:
        max_attempts: 최대 시도 횟수
        base_delay: 기본 대기 시간 (초)
        multiplier: 대기 시간 증가 배수
        max_delay: 최대 대기 시간 (초)
        retryable_exceptions: 재시도 대상 예외 튜플

    Usage:
        @exponential_backoff(max_attempts=3, base_delay=3)
        async def call_api():
            ...
    """

    def decorator(func: Callable[P, Awaitable[T]]) -> Callable[P, Awaitable[T]]:
        @wraps(func)
        async def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
            last_exception = None

            for attempt in range(max_attempts):
                try:
                    awaitable = cast(Awaitable[T], func(*args, **kwargs))
                    return await awaitable
                except retryable_exceptions as e:
                    last_exception = e

                    if attempt < max_attempts - 1:
                        delay = min(base_delay * (multiplier**attempt), max_delay)
                        logger.warning(
                            "Retry scheduled",
                            function=func.__name__,
                            attempt=attempt + 1,
                            max_attempts=max_attempts,
                            delay=delay,
                            error=str(e),
                        )
                        await asyncio.sleep(delay)
                    else:
                        logger.error(
                            "Max retries exceeded",
                            function=func.__name__,
                            attempts=max_attempts,
                            error=str(e),
                        )

            raise last_exception  # type: ignore[misc]

        return wrapper

    return decorator


def is_retryable_error(error: Exception) -> bool:
    """재시도 가능한 오류인지 확인."""
    error_str = str(error).lower()
    retryable_patterns = [
        "throttling",
        "rate limit",
        "too many requests",
        "service unavailable",
        "internal server error",
        "connection",
        "timeout",
    ]
    return any(pattern in error_str for pattern in retryable_patterns)


def wrap_retryable_error(error: Exception) -> Exception:
    """오류를 적절한 재시도 가능 오류로 래핑."""
    error_str = str(error).lower()

    if "throttling" in error_str or "rate limit" in error_str:
        return ThrottlingError(str(error))
    elif "service unavailable" in error_str:
        return ServiceUnavailableError(str(error))

    return error
