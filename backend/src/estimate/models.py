"""견적 기능 데이터 모델."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class UploadedFile(BaseModel):
    """업로드된 파일 정보."""

    file_id: str
    file_name: str
    file_type: str  # xlsx, xls, pdf
    size_mb: float
    s3_key: str
    uploaded_at: datetime = Field(default_factory=datetime.now)


class SheetPreview(BaseModel):
    """시트 미리보기 (간결한 메타데이터)."""

    name: str  # 시트명
    row_count: int  # 행 수
    columns: list[str]  # 컬럼명 (앞 8개, Unnamed 제외)
    sample_values: str  # 샘플 값 (앞 2행 요약, 100자 제한)


class FileMetadata(BaseModel):
    """파일 메타데이터 (간결한 미리보기)."""

    file_name: str
    file_type: str  # xlsx, xls, pdf
    sheets: list[SheetPreview]

    def to_context_string(self) -> str:
        """Agent context에 포함할 문자열 생성."""
        # PDF 파일
        if self.file_type == "pdf":
            lines = ["## PDF 문서\n"]
            for sheet in self.sheets:
                lines.append(f"**{sheet.name}**")
                if sheet.sample_values:
                    lines.append(f"- 미리보기: {sheet.sample_values}")
                lines.append("")
            lines.append("read_pdf_page()로 전체 요약 또는 특정 페이지를 조회하세요.")
            return "\n".join(lines)

        # Excel 파일
        lines = ["## 시트 목록\n"]

        for sheet in self.sheets:
            lines.append(f"**{sheet.name}** ({sheet.row_count}행)")
            if sheet.columns:
                lines.append(f"- 컬럼: {', '.join(sheet.columns)}")
            if sheet.sample_values:
                lines.append(f"- 샘플: {sheet.sample_values}")
            lines.append("")

        lines.append("필요한 시트는 get_sheet_data(sheet_name) 도구로 조회하세요.")
        return "\n".join(lines)


class EstimateResult(BaseModel):
    """생성된 견적서 결과."""

    filename: str
    content: bytes  # Excel 바이트
    created_at: datetime = Field(default_factory=datetime.now)

    class Config:
        arbitrary_types_allowed = True


class FileContext(BaseModel):
    """대화에 연결된 파일 컨텍스트."""

    conversation_id: str
    file: UploadedFile
    metadata: Optional[FileMetadata] = None  # 미리보기
    estimate: Optional[EstimateResult] = None  # 생성된 견적서
    created_at: datetime = Field(default_factory=datetime.now)

    class Config:
        arbitrary_types_allowed = True


class ServerSpec(BaseModel):
    """파싱된 서버 스펙."""

    hostname: Optional[str] = None
    cpu: int
    memory_gb: int
    storage_gb: int = 0
    os: str = "Linux"
    purpose: Optional[str] = None  # web, was, db, batch
    db_engine: Optional[str] = None
    mapped_service: Optional[str] = None
    mapped_instance_type: Optional[str] = None
    alternatives: list[dict] = Field(default_factory=list)
    notes: Optional[str] = None


class EstimateItem(BaseModel):
    """견적 항목."""

    category: str
    purpose: str
    service: str
    detail: str
    hourly_rate: Optional[float] = None
    hours: int = 730
    quantity: int = 1
    monthly_cost: Optional[float] = None
    monthly_cost_ri: Optional[float] = None
    note: Optional[str] = None
