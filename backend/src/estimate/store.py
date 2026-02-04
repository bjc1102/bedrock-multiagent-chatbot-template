"""파일 컨텍스트 저장소.

conversation_id를 키로 업로드된 파일 정보를 관리합니다.
"""

from datetime import datetime, timedelta
from typing import Optional
from contextvars import ContextVar
import structlog

from .models import FileContext, FileMetadata, UploadedFile, EstimateResult

logger = structlog.get_logger()

# 현재 요청의 파일 컨텍스트 (get_sheet_data 도구에서 사용)
_current_context: ContextVar[Optional[FileContext]] = ContextVar(
    "_current_context", default=None
)


class FileStore:
    """conversation_id 기반 파일 저장소."""

    def __init__(self, ttl_hours: int = 2):
        self._files: dict[str, FileContext] = {}
        self._ttl = timedelta(hours=ttl_hours)

    def add(self, conversation_id: str, file: UploadedFile) -> FileContext:
        """파일을 conversation에 연결."""
        # 기존 파일이 있으면 S3에서 삭제
        existing = self._files.get(conversation_id)
        if existing:
            self._delete_s3_file(existing.file.s3_key)

        context = FileContext(
            conversation_id=conversation_id,
            file=file,
        )
        self._files[conversation_id] = context

        logger.info(
            "File added to conversation",
            conversation_id=conversation_id,
            file_id=file.file_id,
            file_name=file.file_name,
        )
        return context

    def get(self, conversation_id: str) -> Optional[FileContext]:
        """conversation의 파일 컨텍스트 조회."""
        context = self._files.get(conversation_id)
        if context and self._is_expired(context):
            self.remove(conversation_id)
            return None
        return context

    def get_by_file_id(self, file_id: str) -> Optional[FileContext]:
        """file_id로 파일 컨텍스트 조회."""
        for context in self._files.values():
            if context.file.file_id == file_id:
                if self._is_expired(context):
                    self.remove(context.conversation_id)
                    return None
                return context
        return None

    def update_metadata(self, conversation_id: str, metadata: FileMetadata) -> bool:
        """파일 메타데이터 업데이트."""
        context = self._files.get(conversation_id)
        if not context:
            return False

        context.metadata = metadata
        return True

    def save_estimate(self, conversation_id: str, filename: str, content: bytes) -> bool:
        """생성된 견적서 저장."""
        context = self._files.get(conversation_id)
        if not context:
            return False

        context.estimate = EstimateResult(filename=filename, content=content)
        logger.info(
            "Estimate saved",
            conversation_id=conversation_id,
            filename=filename,
        )
        return True

    def get_estimate(self, conversation_id: str) -> EstimateResult | None:
        """생성된 견적서 조회."""
        context = self._files.get(conversation_id)
        if context and context.estimate:
            return context.estimate
        return None

    def set_current_context(self, context: Optional[FileContext]) -> None:
        """현재 요청의 파일 컨텍스트 설정 (get_sheet_data 도구에서 사용)."""
        _current_context.set(context)

    def get_current_context(self) -> Optional[FileContext]:
        """현재 요청의 파일 컨텍스트 조회."""
        return _current_context.get()

    def remove(self, conversation_id: str) -> bool:
        """conversation의 파일 제거."""
        context = self._files.pop(conversation_id, None)
        if context:
            self._delete_s3_file(context.file.s3_key)
            logger.info(
                "File removed from conversation",
                conversation_id=conversation_id,
                file_id=context.file.file_id,
            )
            return True
        return False

    def cleanup_expired(self) -> int:
        """만료된 파일 정리."""
        now = datetime.now()
        expired = [
            cid
            for cid, ctx in self._files.items()
            if (now - ctx.created_at) > self._ttl
        ]
        for cid in expired:
            self.remove(cid)
        return len(expired)

    def _is_expired(self, context: FileContext) -> bool:
        return (datetime.now() - context.created_at) > self._ttl

    def _delete_s3_file(self, s3_key: str) -> None:
        try:
            from .s3_handler import S3Handler

            handler = S3Handler()
            handler.delete(s3_key)
        except Exception as e:
            logger.warning("Failed to delete S3 file", s3_key=s3_key, error=str(e))


# 싱글톤 인스턴스
file_store = FileStore()
