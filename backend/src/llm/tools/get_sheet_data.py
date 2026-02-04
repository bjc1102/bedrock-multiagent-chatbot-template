"""시트 데이터 조회 도구.

Agent가 파일 미리보기를 보고 필요한 시트를 선택하여 전체 데이터를 조회합니다.
"""

from pathlib import Path
from strands import tool
import structlog
import tempfile
import os
import pandas as pd

from src.estimate.store import file_store
from src.estimate.s3_handler import download_from_s3

logger = structlog.get_logger()


@tool
def get_sheet_data(
    sheet_name: str,
    max_rows: int = 200,
    start_row: int = 0,
) -> dict:
    """
    특정 시트의 전체 데이터를 조회합니다.

    파일 미리보기에서 필요한 시트를 확인한 후,
    이 도구로 전체 데이터를 조회하세요.

    Args:
        sheet_name: 조회할 시트명 (미리보기에서 확인한 이름)
        max_rows: 최대 행 수 (기본 200)
        start_row: 시작 행 (페이징용)

    Returns:
        {
            "success": true,
            "sheet_name": "병원별 서버 리소스 정보",
            "total_rows": 112,
            "returned_rows": 112,
            "markdown_table": "| 병원 | 서버 | CPU | Memory | Disk |\\n...",
            "has_more": false
        }

    Example:
        # 미리보기에서 "병원별 서버 리소스 정보" 시트가 112행임을 확인
        # 전체 데이터 조회:
        get_sheet_data(sheet_name="병원별 서버 리소스 정보")
    """
    # 현재 conversation의 파일 컨텍스트 조회
    context = file_store.get_current_context()
    if not context:
        return {"success": False, "error": "업로드된 파일이 없습니다."}

    file_info = context.file
    if not file_info.s3_key:
        return {"success": False, "error": "파일이 S3에 저장되어 있지 않습니다."}

    # Excel 파일만 지원
    if file_info.file_type not in ("xlsx", "xls"):
        return {
            "success": False,
            "error": f"Excel 파일만 지원됩니다. (현재: {file_info.file_type})",
        }

    tmp_path = None
    try:
        # S3에서 파일 다운로드
        with tempfile.NamedTemporaryFile(
            suffix=f".{file_info.file_type}", delete=False
        ) as tmp:
            tmp_path = tmp.name
            download_from_s3(file_info.s3_key, Path(tmp_path))

        # 시트 데이터 읽기
        try:
            df = pd.read_excel(tmp_path, sheet_name=sheet_name)
        except ValueError:
            return {"success": False, "error": f"시트를 찾을 수 없습니다: {sheet_name}"}

        total_rows = len(df)

        # 페이징 적용
        df = df.iloc[start_row : start_row + max_rows]

        # 마크다운 테이블 변환
        markdown = _dataframe_to_markdown(df)

        logger.info(
            "Sheet data retrieved",
            sheet_name=sheet_name,
            total_rows=total_rows,
            returned_rows=len(df),
        )

        return {
            "success": True,
            "sheet_name": sheet_name,
            "total_rows": total_rows,
            "returned_rows": len(df),
            "start_row": start_row,
            "markdown_table": markdown,
            "has_more": start_row + len(df) < total_rows,
        }

    except Exception as e:
        logger.error("Sheet data retrieval failed", sheet_name=sheet_name, error=str(e))
        return {"success": False, "error": str(e)}
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)


def _dataframe_to_markdown(df: pd.DataFrame) -> str:
    """DataFrame을 마크다운 테이블로 변환."""
    if df.empty:
        return "(빈 시트)"

    lines: list[str] = []

    # 컬럼명 정리
    cols: list[str] = []
    for col in df.columns:
        col_str = str(col)
        if col_str.startswith("Unnamed"):
            col_str = ""
        cols.append(col_str[:25])

    lines.append("| " + " | ".join(cols) + " |")
    lines.append("|" + "|".join(["---"] * len(cols)) + "|")

    for _, row in df.iterrows():
        vals: list[str] = []
        for v in row.values:
            if pd.isna(v):
                vals.append("")
            else:
                vals.append(str(v)[:30])
        lines.append("| " + " | ".join(vals) + " |")

    return "\n".join(lines)
