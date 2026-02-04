"""Bedrock Chat UI Backend - FastAPI Application."""

from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import structlog
import logging

from src.api import chat, models, estimate
from src.api.errors import register_error_handlers
from src.estimate import file_store

logger = structlog.get_logger()


# Health check 경로 로깅 제외 필터
class HealthCheckFilter(logging.Filter):
    """Health check 요청을 로그에서 제외."""

    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        # /health 경로 요청은 로그에서 제외
        if "/health" in message:
            return False
        return True


# uvicorn access 로거에 필터 적용
logging.getLogger("uvicorn.access").addFilter(HealthCheckFilter())


async def file_cleanup_loop():
    """주기적 파일 정리 태스크."""
    import asyncio

    # 30분마다 정리
    interval = 30 * 60

    while True:
        await asyncio.sleep(interval)
        count = file_store.cleanup_expired()
        if count > 0:
            logger.info("Cleaned up expired files", count=count)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """애플리케이션 시작/종료 시 실행."""
    import asyncio

    logger.info("Starting Bedrock Chat UI Backend")

    cleanup_task = asyncio.create_task(file_cleanup_loop())

    yield

    cleanup_task.cancel()
    try:
        await cleanup_task
    except asyncio.CancelledError:
        pass

    logger.info("Shutting down Bedrock Chat UI Backend")


app = FastAPI(
    title="Bedrock Chat UI",
    description="AWS Bedrock 기반 AI Chat API",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 프로덕션에서는 특정 도메인으로 제한
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# RFC 7807 에러 핸들러 등록
register_error_handlers(app)

# API 라우터 등록 (v1)
API_V1_PREFIX = "/api/v1"
app.include_router(chat.router, prefix=API_V1_PREFIX, tags=["chat"])
app.include_router(models.router, prefix=API_V1_PREFIX, tags=["models"])
app.include_router(estimate.router, prefix=API_V1_PREFIX, tags=["estimate"])

# 하위 호환성: /api 경로도 v1으로 동작 (선택적)
app.include_router(chat.router, prefix="/api", tags=["chat"], include_in_schema=False)
app.include_router(models.router, prefix="/api", tags=["models"], include_in_schema=False)
app.include_router(estimate.router, prefix="/api", tags=["estimate"], include_in_schema=False)


@app.get("/health")
async def health_check():
    """헬스체크 엔드포인트."""
    return {"status": True, "message": "OK"}


# 프로덕션: 빌드된 프론트엔드 정적 파일 서빙
import os

if os.path.exists("/app/static"):
    app.mount("/", StaticFiles(directory="/app/static", html=True), name="static")
