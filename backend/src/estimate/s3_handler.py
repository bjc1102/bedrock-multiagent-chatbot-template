"""S3 파일 핸들러."""

import boto3
from pathlib import Path
import structlog

from config.estimate_settings import get_estimate_settings

logger = structlog.get_logger()

_settings = get_estimate_settings()
_s3 = boto3.client("s3")


def upload_to_s3(content: bytes, conversation_id: str, file_name: str) -> str:
    """
    파일을 S3에 업로드.

    Args:
        content: 파일 바이트
        conversation_id: 대화 ID
        file_name: 파일명

    Returns:
        S3 key
    """
    key = f"{_settings.s3_prefix}/{conversation_id}/{file_name}"
    _s3.put_object(Bucket=_settings.s3_bucket, Key=key, Body=content)
    logger.info("S3 upload", key=key)
    return key


def download_from_s3(s3_key: str, local_path: Path) -> Path:
    """
    S3에서 파일 다운로드.

    Args:
        s3_key: S3 key
        local_path: 로컬 저장 경로

    Returns:
        다운로드된 파일 경로
    """
    _s3.download_file(_settings.s3_bucket, s3_key, str(local_path))
    logger.info("S3 download", key=s3_key)
    return local_path


def delete_from_s3(s3_key: str) -> None:
    """S3 파일 삭제."""
    _s3.delete_object(Bucket=_settings.s3_bucket, Key=s3_key)
    logger.info("S3 delete", key=s3_key)


# 하위 호환을 위한 클래스 (기존 코드에서 사용 중)
class S3Handler:
    def __init__(self):
        pass

    def upload(self, content: bytes, conversation_id: str, file_name: str) -> str:
        return upload_to_s3(content, conversation_id, file_name)

    def download(self, s3_key: str, local_path: Path) -> Path:
        return download_from_s3(s3_key, local_path)

    def delete(self, s3_key: str) -> None:
        delete_from_s3(s3_key)
