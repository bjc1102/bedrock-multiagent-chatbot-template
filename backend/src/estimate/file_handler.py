"""파일 검증."""

from pathlib import Path
from typing import BinaryIO

from config.estimate_settings import get_estimate_settings


class FileValidationError(Exception):
    """파일 검증 실패."""

    pass


MAGIC_BYTES = {
    "xlsx": b"PK\x03\x04",  # ZIP (Office Open XML)
    "xls": b"\xd0\xcf\x11\xe0",  # OLE Compound
    "pdf": b"%PDF",
}


def validate_file(file: BinaryIO, filename: str) -> dict:
    """
    파일 검증.

    Args:
        file: 파일 객체
        filename: 파일명

    Returns:
        {"file_type": "xlsx", "size_mb": 2.5}

    Raises:
        FileValidationError: 검증 실패
    """
    settings = get_estimate_settings()
    allowed = set(settings.allowed_extensions_list)

    # 확장자 검증
    ext = Path(filename).suffix.lower().lstrip(".")
    if ext not in allowed:
        raise FileValidationError(
            f"지원하지 않는 파일 형식입니다. 지원 형식: {', '.join(allowed)}"
        )

    # 파일 크기 검증
    file.seek(0, 2)
    size_bytes = file.tell()
    file.seek(0)

    size_mb = size_bytes / (1024 * 1024)
    if size_mb > settings.max_file_size_mb:
        raise FileValidationError(
            f"파일 크기가 너무 큽니다. "
            f"최대 {settings.max_file_size_mb}MB (현재: {size_mb:.1f}MB)"
        )

    # Magic byte로 실제 파일 타입 확인
    header = file.read(8)
    file.seek(0)

    detected_type = None
    for file_type, magic in MAGIC_BYTES.items():
        if header.startswith(magic):
            detected_type = file_type
            break

    if detected_type is None:
        raise FileValidationError(
            "파일 형식을 확인할 수 없습니다. 올바른 Excel 또는 PDF 파일인지 확인해주세요."
        )

    return {"file_type": detected_type, "size_mb": size_mb}
