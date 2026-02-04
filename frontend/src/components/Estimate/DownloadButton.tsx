import { useState } from 'react';
import { Download, Loader2, CheckCircle2 } from 'lucide-react';
import { useEstimateStore } from '../../stores/estimateStore';
import { useChatStore } from '../../stores/chatStore';
import { downloadEstimate } from '../../api/estimate';

export default function DownloadButton() {
  const { file, status } = useEstimateStore();
  const { currentConversationId } = useChatStore();
  const [isDownloading, setIsDownloading] = useState(false);
  const [downloadComplete, setDownloadComplete] = useState(false);

  const handleDownload = async () => {
    if (!currentConversationId || isDownloading) return;

    setIsDownloading(true);
    setDownloadComplete(false);

    try {
      const blob = await downloadEstimate(currentConversationId);

      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `aws-estimate-${file?.fileName || 'report'}.xlsx`;
      document.body.appendChild(a);
      a.click();

      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);

      setDownloadComplete(true);
      setTimeout(() => setDownloadComplete(false), 3000);
    } catch {
    } finally {
      setIsDownloading(false);
    }
  };

  if (status !== 'uploaded' || !file) return null;

  return (
    <button
      onClick={handleDownload}
      disabled={isDownloading}
      className={`
        flex items-center gap-2 px-4 py-2 rounded-lg font-medium text-sm transition-all duration-200
        ${downloadComplete 
          ? 'bg-green-600 text-white hover:bg-green-700' 
          : 'bg-[var(--color-primary)] text-white hover:bg-[var(--color-primary-hover)]'
        }
        disabled:opacity-70 disabled:cursor-not-allowed
      `}
    >
      {isDownloading ? (
        <Loader2 size={16} className="animate-spin" />
      ) : downloadComplete ? (
        <CheckCircle2 size={16} />
      ) : (
        <Download size={16} />
      )}
      <span>
        {isDownloading ? '다운로드 중...' : downloadComplete ? '다운로드 완료' : '견적서 다운로드'}
      </span>
    </button>
  );
}
