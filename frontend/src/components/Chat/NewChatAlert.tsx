import { AlertTriangle } from 'lucide-react';

interface NewChatAlertProps {
  onConfirm: () => void;
  onCancel: () => void;
}

export default function NewChatAlert({ onConfirm, onCancel }: NewChatAlertProps) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm animate-fade-in">
      <div 
        className="w-full max-w-sm p-6 rounded-2xl shadow-xl transform transition-all scale-100"
        style={{
          backgroundColor: 'var(--bg-secondary)',
          border: '1px solid var(--border-color)',
        }}
      >
        <div className="flex flex-col items-center text-center gap-4">
          <div className="p-3 rounded-full bg-yellow-500/10 text-yellow-500">
            <AlertTriangle size={32} />
          </div>
          
          <div className="space-y-2">
            <p className="text-sm text-[var(--text-secondary)]">
              대화 내용이 초기화됩니다.
            </p>
            <h3 className="text-lg font-semibold text-[var(--text-primary)]">
              새 대화를 시작하겠습니까?
            </h3>
          </div>

          <div className="flex w-full gap-3 mt-4">
            <button
              onClick={onCancel}
              className="flex-1 px-4 py-2.5 rounded-xl text-sm font-medium text-[var(--text-primary)] hover:bg-[var(--bg-tertiary)] transition-colors"
            >
              취소
            </button>
            <button
              onClick={onConfirm}
              className="flex-1 px-4 py-2.5 rounded-xl text-sm font-medium bg-[var(--color-primary)] text-white hover:bg-[var(--color-primary-hover)] transition-colors"
            >
              새 대화 시작
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
