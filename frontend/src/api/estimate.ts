const API_BASE = import.meta.env.VITE_API_URL || '/api';

export interface SheetPreview {
  name: string;
  row_count: number;
  columns: string[];
  sample_values: string;
}

export interface FileMetadata {
  file_name: string;
  file_type: string;
  sheets: SheetPreview[];
}

export interface UploadResponse {
  conversation_id: string;
  file_id: string;
  file_name: string;
  file_type: string;
  size_mb: number;
  message: string;
  metadata?: FileMetadata;
}

export interface FileInfo {
  conversation_id: string;
  file_id: string;
  file_name: string;
  file_type: string;
  size_mb: number;
  has_metadata: boolean;
}

/**
 * 파일 업로드 (conversation_id에 연결)
 */
export async function uploadFile(file: File, conversationId: string): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('conversation_id', conversationId);

  const response = await fetch(`${API_BASE}/estimate/upload`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Upload failed: ${response.status}`);
  }

  return response.json();
}

/**
 * 파일 정보 조회
 */
export async function getFileInfo(conversationId: string): Promise<FileInfo> {
  const response = await fetch(`${API_BASE}/estimate/${conversationId}/file`);

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Failed to get file info: ${response.status}`);
  }

  return response.json();
}

/**
 * 파일 삭제
 */
export async function deleteFile(conversationId: string): Promise<void> {
  const response = await fetch(`${API_BASE}/estimate/${conversationId}/file`, {
    method: 'DELETE',
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Delete failed: ${response.status}`);
  }
}

/**
 * 견적서 다운로드
 */
export async function downloadEstimate(conversationId: string): Promise<Blob> {
  const response = await fetch(`${API_BASE}/estimate/${conversationId}/download`);

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Download failed: ${response.status}`);
  }

  return response.blob();
}
