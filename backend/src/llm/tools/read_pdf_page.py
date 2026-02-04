"""PDF 페이지 읽기 도구.

fitz(PyMuPDF) 기반으로 PDF 페이지 텍스트를 추출합니다.
VL 모델 호출 없이 빠르게 PDF 내용을 읽을 수 있습니다.
"""

import tempfile
import os
from pathlib import Path
from strands import tool
import structlog

from src.estimate.store import file_store
from src.estimate.s3_handler import download_from_s3

logger = structlog.get_logger()


@tool
def read_pdf_page(
    page_number: int | None = None,
    include_tables: bool = True,
) -> dict:
    """
    PDF 페이지의 텍스트를 추출합니다.

    fitz(PyMuPDF) 기반으로 VL 모델 호출 없이 빠르게 텍스트를 읽습니다.
    비용 보고서, 청구서 등 텍스트 기반 PDF 분석에 적합합니다.

    Args:
        page_number: 읽을 페이지 번호 (1-based). None이면 전체 페이지 요약.
        include_tables: 표 형식 추출 시도 여부 (기본 True)

    Returns:
        {
            "success": true,
            "total_pages": 10,
            "page_number": 3,
            "content": "페이지 텍스트 내용...",
            "tables": ["| 컬럼1 | 컬럼2 |\\n..."]  # 표 감지 시
        }

    Example:
        # 전체 페이지 요약 조회
        read_pdf_page()

        # 특정 페이지 읽기
        read_pdf_page(page_number=2)

        # 표 추출 없이 텍스트만
        read_pdf_page(page_number=2, include_tables=False)
    """
    try:
        import fitz
    except ImportError:
        return {"success": False, "error": "PyMuPDF가 설치되어 있지 않습니다."}

    # 현재 conversation의 파일 컨텍스트 조회
    context = file_store.get_current_context()
    if not context:
        return {"success": False, "error": "업로드된 파일이 없습니다."}

    # PDF 파일 확인
    if context.file.file_type != "pdf":
        return {
            "success": False,
            "error": f"PDF 파일이 아닙니다. (현재: {context.file.file_type})",
        }

    if not context.file.s3_key:
        return {"success": False, "error": "파일이 S3에 저장되어 있지 않습니다."}

    tmp_path = None
    try:
        # S3에서 파일 다운로드
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp_path = tmp.name
            download_from_s3(context.file.s3_key, Path(tmp_path))

        doc = fitz.open(tmp_path)
        total_pages = len(doc)

        # 페이지 번호 검증
        if page_number is not None:
            if page_number < 1 or page_number > total_pages:
                doc.close()
                return {
                    "success": False,
                    "error": f"페이지 번호가 범위를 벗어났습니다. (1-{total_pages})",
                }

        # 전체 요약 모드
        if page_number is None:
            summary = _extract_pdf_summary(doc)
            doc.close()

            logger.info(
                "PDF summary extracted",
                total_pages=total_pages,
                summary_length=len(summary),
            )

            return {
                "success": True,
                "total_pages": total_pages,
                "mode": "summary",
                "content": summary,
            }

        # 특정 페이지 추출
        page = doc[page_number - 1]
        content = page.get_text()

        result = {
            "success": True,
            "total_pages": total_pages,
            "page_number": page_number,
            "content": content,
        }

        # 표 추출 시도
        if include_tables:
            tables = _extract_tables_from_page(page)
            if tables:
                result["tables"] = tables

        doc.close()

        logger.info(
            "PDF page extracted",
            page_number=page_number,
            content_length=len(content),
            tables_count=len(result.get("tables", [])),
        )

        return result

    except Exception as e:
        logger.error("PDF read failed", error=str(e))
        return {"success": False, "error": str(e)}
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)


def _extract_pdf_summary(doc) -> str:
    """PDF 전체 요약 추출."""
    lines = [f"PDF 문서 ({len(doc)}페이지)\n"]

    for page_num in range(min(len(doc), 10)):  # 최대 10페이지까지
        page = doc[page_num]
        text = page.get_text()

        # 페이지 미리보기 (처음 200자)
        preview = text[:200].replace("\n", " ").strip()
        if len(text) > 200:
            preview += "..."

        lines.append(f"[페이지 {page_num + 1}] {preview}")

    if len(doc) > 10:
        lines.append(f"\n... 외 {len(doc) - 10}페이지")

    return "\n\n".join(lines)


def _extract_tables_from_page(page) -> list[str]:
    """페이지에서 표 형식 데이터 추출 시도."""
    tables = []

    # 텍스트 블록 기반 표 감지
    blocks = page.get_text("dict")["blocks"]

    # 금액 패턴이 포함된 라인 수집
    cost_lines = []
    for block in blocks:
        if "lines" not in block:
            continue
        for line in block["lines"]:
            line_text = "".join(span["text"] for span in line["spans"])
            # 금액 패턴 감지 ($, ₩, 숫자.숫자)
            if _has_cost_pattern(line_text):
                cost_lines.append(line_text.strip())

    # 비용 라인이 있으면 표로 포맷
    if cost_lines:
        table_lines = ["| 항목 |", "|------|"]
        for line in cost_lines[:50]:  # 최대 50줄
            table_lines.append(f"| {line} |")
        tables.append("\n".join(table_lines))

    return tables


def _has_cost_pattern(text: str) -> bool:
    """텍스트에 비용 관련 패턴이 있는지 확인."""
    import re

    patterns = [
        r"\$[\d,]+\.?\d*",  # $1,234.56
        r"₩[\d,]+",  # ₩1,234
        r"USD\s*[\d,]+",  # USD 1234
        r"KRW\s*[\d,]+",  # KRW 1234
        r"\d+\.\d{2}\s*(USD|KRW|\$)",  # 123.45 USD
    ]

    for pattern in patterns:
        if re.search(pattern, text):
            return True
    return False
