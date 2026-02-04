"""견적 파일 업로드 API.

conversation_id에 파일을 연결하여 관리합니다.
"""

from typing import Optional
from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from pydantic import BaseModel
from uuid import uuid4
import structlog
import io

from src.estimate.models import UploadedFile, FileMetadata, SheetPreview
from src.estimate.store import file_store
from src.estimate.file_handler import validate_file, FileValidationError
from src.estimate.s3_handler import upload_to_s3
from src.estimate.metadata_extractor import extract_metadata

logger = structlog.get_logger()
router = APIRouter()


class SheetPreviewResponse(BaseModel):
    """시트 미리보기 응답."""

    name: str
    row_count: int
    columns: list[str]
    sample_values: str


class FileMetadataResponse(BaseModel):
    """파일 메타데이터 응답."""

    file_name: str
    file_type: str
    sheets: list[SheetPreviewResponse]


class UploadResponse(BaseModel):
    """파일 업로드 응답."""

    conversation_id: str
    file_id: str
    file_name: str
    file_type: str
    size_mb: float
    message: str
    metadata: Optional[FileMetadataResponse] = None


class FileInfoResponse(BaseModel):
    """파일 정보 응답."""

    conversation_id: str
    file_id: str
    file_name: str
    file_type: str
    size_mb: float
    has_metadata: bool


@router.post("/estimate/upload", response_model=UploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    conversation_id: str = Form(...),
):
    """
    서버 현황표 파일 업로드.

    - 지원 형식: xlsx, xls, pdf
    - 최대 크기: 10MB
    - conversation_id에 파일을 연결 (기존 파일은 교체)
    """
    try:
        content = await file.read()
        file_buffer = io.BytesIO(content)
        file_name = file.filename or "unknown"

        # 파일 검증
        validation = validate_file(file_buffer, file_name)

        # S3 업로드
        s3_key = upload_to_s3(content, conversation_id, file_name)

        # 파일 정보 생성
        file_id = str(uuid4())
        uploaded_file = UploadedFile(
            file_id=file_id,
            file_name=file_name,
            file_type=validation["file_type"],
            size_mb=validation["size_mb"],
            s3_key=s3_key,
        )

        # 메타데이터 추출 (미리보기)
        file_buffer.seek(0)
        metadata: Optional[FileMetadata] = None
        metadata_response: Optional[FileMetadataResponse] = None
        try:
            metadata = extract_metadata(
                file_buffer, file_name, validation["file_type"]
            )
            # Response 변환
            metadata_response = FileMetadataResponse(
                file_name=metadata.file_name,
                file_type=metadata.file_type,
                sheets=[
                    SheetPreviewResponse(
                        name=s.name,
                        row_count=s.row_count,
                        columns=s.columns,
                        sample_values=s.sample_values,
                    )
                    for s in metadata.sheets
                ],
            )
        except Exception as e:
            logger.warning("Failed to extract metadata", error=str(e))

        # 스토어에 저장 (기존 파일 교체)
        file_store.add(conversation_id, uploaded_file)
        if metadata:
            file_store.update_metadata(conversation_id, metadata)

        logger.info(
            "File uploaded",
            conversation_id=conversation_id,
            file_id=file_id,
            file_name=file_name,
            file_type=validation["file_type"],
            has_metadata=metadata is not None,
        )

        return UploadResponse(
            conversation_id=conversation_id,
            file_id=file_id,
            file_name=file_name,
            file_type=validation["file_type"],
            size_mb=validation["size_mb"],
            message="파일이 업로드되었습니다.",
            metadata=metadata_response,
        )

    except FileValidationError as e:
        logger.warning("File validation failed", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("File upload error", error=str(e))
        raise HTTPException(status_code=500, detail="파일 업로드 중 오류가 발생했습니다.")


@router.get("/estimate/{conversation_id}/file", response_model=FileInfoResponse)
async def get_file_info(conversation_id: str):
    """conversation에 연결된 파일 정보 조회."""
    context = file_store.get(conversation_id)
    if not context:
        raise HTTPException(status_code=404, detail="파일이 없습니다.")

    return FileInfoResponse(
        conversation_id=conversation_id,
        file_id=context.file.file_id,
        file_name=context.file.file_name,
        file_type=context.file.file_type,
        size_mb=context.file.size_mb,
        has_metadata=context.metadata is not None,
    )


@router.delete("/estimate/{conversation_id}/file")
async def delete_file(conversation_id: str):
    """conversation의 파일 삭제."""
    if file_store.remove(conversation_id):
        return {"message": "파일이 삭제되었습니다."}
    raise HTTPException(status_code=404, detail="파일이 없습니다.")


@router.get("/estimate/{conversation_id}/download")
async def download_estimate(conversation_id: str):
    """생성된 견적서 다운로드."""
    from fastapi.responses import Response

    estimate = file_store.get_estimate(conversation_id)
    if not estimate:
        raise HTTPException(status_code=404, detail="견적서가 없습니다. 먼저 견적서를 생성해주세요.")

    return Response(
        content=estimate.content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="{estimate.filename}"'
        },
    )
