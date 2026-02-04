"""파일 메타데이터 추출기.

업로드된 파일에서 간결한 미리보기를 추출합니다.
Agent가 이 정보를 보고 어떤 시트를 상세 조회할지 판단합니다.
"""

from typing import BinaryIO
import structlog
import pandas as pd

from .models import FileMetadata, SheetPreview

logger = structlog.get_logger()


def extract_metadata(
    file_buffer: BinaryIO,
    file_name: str,
    file_type: str,
) -> FileMetadata:
    """
    파일에서 간결한 메타데이터를 추출합니다.

    Args:
        file_buffer: 파일 바이너리 스트림
        file_name: 파일명
        file_type: 파일 타입 (xlsx, xls, pdf)

    Returns:
        FileMetadata 객체 (~1,500자)

    Raises:
        ValueError: 지원하지 않는 파일 형식
    """
    if file_type in ("xlsx", "xls"):
        return _extract_metadata_excel(file_buffer, file_name, file_type)
    elif file_type == "pdf":
        return _extract_metadata_pdf(file_buffer, file_name)
    else:
        raise ValueError(f"지원하지 않는 파일 형식: {file_type}")


def _extract_metadata_excel(
    file_buffer: BinaryIO,
    file_name: str,
    file_type: str,
) -> FileMetadata:
    """Excel 파일 메타데이터 추출."""
    xlsx = pd.ExcelFile(file_buffer)
    sheets: list[SheetPreview] = []

    for sheet_name in xlsx.sheet_names:
        try:
            df = pd.read_excel(xlsx, sheet_name=sheet_name)

            # 컬럼명 정리 (Unnamed 제외, 앞 8개)
            columns = [
                str(col)[:15]
                for col in df.columns
                if not str(col).startswith("Unnamed")
            ][:8]

            # 샘플 값 (앞 2행, 100자 제한)
            sample_values = _extract_sample_values(df, max_rows=2, max_chars=100)

            sheets.append(
                SheetPreview(
                    name=sheet_name,
                    row_count=len(df),
                    columns=columns,
                    sample_values=sample_values,
                )
            )
        except Exception as e:
            logger.warning(
                "Failed to extract sheet preview",
                sheet_name=sheet_name,
                error=str(e),
            )
            # 실패해도 빈 시트로 추가
            sheets.append(
                SheetPreview(
                    name=sheet_name,
                    row_count=0,
                    columns=[],
                    sample_values="(읽기 실패)",
                )
            )

    return FileMetadata(
        file_name=file_name,
        file_type=file_type,
        sheets=sheets,
    )


def _extract_metadata_pdf(file_buffer: BinaryIO, file_name: str) -> FileMetadata:
    """PDF 파일 메타데이터 추출."""
    try:
        import fitz  # PyMuPDF
    except ImportError:
        logger.warning("PyMuPDF not installed, PDF preview limited")
        return FileMetadata(
            file_name=file_name,
            file_type="pdf",
            sheets=[
                SheetPreview(
                    name="PDF 문서",
                    row_count=0,
                    columns=["페이지"],
                    sample_values="(PyMuPDF 미설치)",
                )
            ],
        )

    # BytesIO로 변환 (fitz는 read() 가능한 스트림 필요)
    if hasattr(file_buffer, "read"):
        content = file_buffer.read()
        file_buffer.seek(0)  # 되감기
    else:
        content = file_buffer

    doc = fitz.open(stream=content, filetype="pdf")
    page_count = len(doc)

    # 첫 페이지 텍스트 추출 (미리보기용)
    first_page_text = ""
    if page_count > 0:
        first_page_text = doc[0].get_text()[:200]

    doc.close()

    logger.info(
        "PDF metadata extraction completed",
        file_name=file_name,
        page_count=page_count,
    )

    return FileMetadata(
        file_name=file_name,
        file_type="pdf",
        sheets=[
            SheetPreview(
                name=f"PDF ({page_count}페이지)",
                row_count=page_count,
                columns=["페이지"],
                sample_values=first_page_text[:100] + "..." if first_page_text else "",
            )
        ],
    )


def _extract_sample_values(
    df: pd.DataFrame,
    max_rows: int,
    max_chars: int,
) -> str:
    """샘플 값 추출 (간결하게)."""
    if df.empty:
        return ""

    samples: list[str] = []

    for _, row in df.head(max_rows).iterrows():
        vals: list[str] = []
        for i, v in enumerate(row.values):
            col_name = str(df.columns[i])
            if col_name.startswith("Unnamed"):
                continue
            if pd.notna(v):
                vals.append(str(v)[:20])
        if vals:
            samples.append(", ".join(vals[:5]))

    result = " | ".join(samples)
    return result[:max_chars] + "..." if len(result) > max_chars else result
