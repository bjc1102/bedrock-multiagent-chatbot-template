import { useRef, useEffect } from 'react';
import { useChatStore } from '../../stores/chatStore';
import { useEstimateStore } from '../../stores/estimateStore';
import ChatMessage from './ChatMessage';
import ChatInput from './ChatInput';
import FileUpload from '../Estimate/FileUpload';
import { FileText } from 'lucide-react';

export default function ChatArea() {
  const { getCurrentConversation } = useChatStore();
  const { file, status, isEstimateMode } = useEstimateStore();
  const conversation = getCurrentConversation();
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const hasMessages = conversation && conversation.messages.length > 0;

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [conversation?.messages]);

  if (!hasMessages) {
    return (
      <div className="flex-1 flex flex-col items-center justify-center h-full relative">
        <div className="flex flex-col items-center justify-center w-full max-w-2xl px-4 -mt-20">
          <h1 className="text-3xl font-semibold mb-8 text-white">
            무엇이든 물어보세요.
          </h1>
          
          {isEstimateMode ? (
            <div className="w-full space-y-6">
              <FileUpload />
              <ChatInput />
            </div>
          ) : (
            <ChatInput />
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 flex flex-col h-full relative">
      <div className="flex-1 overflow-y-auto scrollbar-hide">
        <div className="w-full max-w-3xl mx-auto px-4 pt-16 pb-40">
          {conversation.messages.map((message) => (
            <ChatMessage key={message.id} message={message} />
          ))}
          <div ref={messagesEndRef} />
        </div>
      </div>
      
      <div className="absolute bottom-0 left-0 w-full bg-gradient-to-t from-[var(--bg-primary)] via-[var(--bg-primary)] to-transparent pt-10 pb-6">
        <div className="w-full max-w-3xl mx-auto px-4">
          {file && status === 'uploaded' && (
            <div className="mb-2 flex items-center">
              <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-[var(--bg-tertiary)] border border-[var(--border-color)] text-xs">
                <FileText className="w-3.5 h-3.5 text-[var(--color-primary)]" />
                <span className="text-[var(--text-secondary)] max-w-[200px] truncate">
                  {file.fileName}
                </span>
              </div>
            </div>
          )}
          <ChatInput />
        </div>
      </div>
    </div>
  );
}
