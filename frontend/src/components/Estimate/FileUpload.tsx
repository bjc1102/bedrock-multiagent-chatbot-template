import { useState, useCallback, useRef } from 'react';
import { UploadCloud, FileText, AlertCircle, Loader2, X, CheckCircle2 } from 'lucide-react';
import { useEstimateStore } from '../../stores/estimateStore';
import { useChatStore } from '../../stores/chatStore';
import { uploadFile } from '../../api/estimate';

const MAX_FILE_SIZE = 10 * 1024 * 1024;
const ALLOWED_TYPES = [
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
  'application/vnd.ms-excel',
  'application/pdf'
];

export default function FileUpload() {
  const [dragActive, setDragActive] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const { file, status, errorMessage, setFile, setStatus, clearFile } = useEstimateStore();
  const { currentConversationId, createConversation } = useChatStore();

  const handleDrag = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  }, []);

  const validateAndUpload = async (uploadedFile: File) => {
    if (status === 'error') {
      clearFile();
    }

    if (!ALLOWED_TYPES.includes(uploadedFile.type) && !uploadedFile.name.match(/\.(xlsx|xls|pdf)$/i)) {
      setStatus('error', '지원되지 않는 파일 형식입니다. (.xlsx, .xls, .pdf)');
      return;
    }

    if (uploadedFile.size > MAX_FILE_SIZE) {
      setStatus('error', '파일 크기는 10MB를 초과할 수 없습니다.');
      return;
    }

    setStatus('uploading');

    try {
      const conversationId = currentConversationId || createConversation();

      const response = await uploadFile(uploadedFile, conversationId);

      setFile({
        fileId: response.file_id,
        fileName: response.file_name,
        fileType: response.file_type,
        sizeMb: response.size_mb,
      }, response.metadata);
    } catch (error) {
      setStatus('error', error instanceof Error ? error.message : '파일 업로드 중 오류가 발생했습니다.');
    }
  };

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      validateAndUpload(e.dataTransfer.files[0]);
    }
  }, [currentConversationId]);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    e.preventDefault();
    if (e.target.files && e.target.files[0]) {
      validateAndUpload(e.target.files[0]);
    }
  };

  const onButtonClick = () => {
    inputRef.current?.click();
  };

  const isLoading = status === 'uploading';
  const isError = status === 'error';
  const isUploaded = status === 'uploaded' && file;

  if (isUploaded) {
    return (
      <div className="w-full max-w-xl mx-auto mt-4 space-y-2 animate-fade-in">
        <div className="flex items-center gap-2 text-green-400 text-sm px-2">
          <CheckCircle2 size={16} />
          <span>파일 업로드 완료</span>
        </div>
        <div className="flex items-center justify-between p-4 rounded-xl bg-[var(--bg-secondary)] border border-green-500/30">
          <div className="flex items-center gap-3 overflow-hidden">
            <div className="p-2 rounded bg-green-500/10">
              <FileText className="w-6 h-6 text-green-400" />
            </div>
            <div className="flex flex-col min-w-0">
              <span className="text-base font-medium text-[var(--text-primary)] truncate">
                {file.fileName}
              </span>
              <span className="text-sm text-[var(--text-secondary)]">
                {file.sizeMb.toFixed(2)} MB
              </span>
            </div>
          </div>
          <button
            onClick={clearFile}
            className="p-2 hover:bg-[var(--bg-tertiary)] rounded-full text-[var(--text-secondary)] hover:text-white transition-colors"
            title="파일 제거"
          >
            <X size={18} />
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="w-full max-w-xl mx-auto mt-4">
      <div
        className={`relative flex flex-col items-center justify-center w-full h-48 rounded-xl transition-all duration-200 ease-in-out border-2 border-dashed
          ${dragActive
            ? 'border-[var(--color-primary)] bg-[var(--bg-secondary)]'
            : 'border-[var(--border-color)] bg-[var(--bg-input)] hover:bg-[var(--bg-secondary)]'
          }
          ${isLoading ? 'opacity-50 pointer-events-none' : 'cursor-pointer'}
        `}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        onClick={onButtonClick}
      >
        <input
          ref={inputRef}
          className="hidden"
          type="file"
          accept=".xlsx,.xls,.pdf"
          onChange={handleChange}
          disabled={isLoading}
        />

        <div className="flex flex-col items-center text-center p-4 space-y-3">
          {isLoading ? (
            <>
              <Loader2 className="w-10 h-10 text-[var(--color-primary)] animate-spin" />
              <p className="text-[var(--text-primary)] font-medium">파일 업로드 중...</p>
            </>
          ) : (
            <>
              <div className={`p-3 rounded-full bg-[var(--bg-tertiary)] ${dragActive ? 'scale-110' : ''} transition-transform`}>
                <UploadCloud className="w-8 h-8 text-[var(--text-secondary)]" />
              </div>
              <div className="space-y-1">
                <p className="text-[var(--text-primary)] font-medium">
                  파일을 드래그하거나 클릭하여 업로드하세요
                </p>
                <p className="text-[var(--text-secondary)] text-sm">
                  PDF, Excel (max. 10MB)
                </p>
              </div>
            </>
          )}
        </div>
      </div>

      {isError && errorMessage && (
        <div className="mt-3 flex items-center gap-2 text-red-400 text-sm animate-fade-in px-2">
          <AlertCircle size={16} />
          <span>{errorMessage}</span>
        </div>
      )}
    </div>
  );
}
