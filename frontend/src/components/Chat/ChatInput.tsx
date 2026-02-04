import { useState, useRef, useEffect } from 'react';
import type { KeyboardEvent } from 'react';
import { Send, Square, Paperclip } from 'lucide-react';
import { useChatStore } from '../../stores/chatStore';
import { useEstimateStore } from '../../stores/estimateStore';
import { chatStream } from '../../api/chat';
import { generateUUID } from '../../utils/uuid';
import type { Message, ProcessStep } from '../../types';

export default function ChatInput() {
  const [input, setInput] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const {
    currentConversationId,
    isStreaming,
    addMessage,
    updateLastMessage,
    addStepToCurrentBlock,
    updateStepInCurrentBlock,
    appendTextToCurrentBlock,
    startNewContentBlock,
    completeAllSteps,
    setStreaming,
    createConversation,
  } = useChatStore();

  const { setEstimateMode } = useEstimateStore();

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 200)}px`;
    }
  }, [input]);

  const handleSubmit = async () => {
    if (!input.trim() || isStreaming) return;

    let convId = currentConversationId;
    if (!convId) {
      convId = createConversation();
    }

    const userMessage: Message = {
      id: generateUUID(),
      role: 'user',
      content: input.trim(),
      timestamp: new Date(),
    };

    addMessage(convId, userMessage);
    setInput('');

    const assistantMessage: Message = {
      id: generateUUID(),
      role: 'assistant',
      content: '',
      contentBlocks: [],
      references: [],
      timestamp: new Date(),
    };
    addMessage(convId, assistantMessage);

    setStreaming(true);

    const currentMessages = useChatStore.getState().conversations.find(c => c.id === convId)?.messages || [];
    const historyMessages = currentMessages.slice(0, -2);

    try {
      let references: Message['references'] = [];
      let currentThinkingId: string | null = null;
      let currentThinkingContent = '';
      let currentToolId: string | null = null;

      for await (const event of chatStream(userMessage.content, convId, historyMessages)) {
        switch (event.type) {
          case 'text':
            if (currentThinkingId) {
              updateStepInCurrentBlock(convId, currentThinkingId, { status: 'completed' });
              currentThinkingId = null;
              currentThinkingContent = '';
            }
            if (currentToolId) {
              updateStepInCurrentBlock(convId, currentToolId, { status: 'completed' });
              currentToolId = null;
            }
            appendTextToCurrentBlock(convId, event.content || '');
            break;

          case 'text_block_end':
            if (currentThinkingId) {
              updateStepInCurrentBlock(convId, currentThinkingId, { status: 'completed' });
              currentThinkingId = null;
              currentThinkingContent = '';
            }
            if (currentToolId) {
              updateStepInCurrentBlock(convId, currentToolId, { status: 'completed' });
              currentToolId = null;
            }
            startNewContentBlock(convId);
            break;

          case 'thinking':
            if (!currentThinkingId) {
              currentThinkingId = generateUUID();
              const step: ProcessStep = {
                id: currentThinkingId,
                type: 'thinking',
                content: '',
                status: 'running',
                timestamp: new Date(),
              };
              addStepToCurrentBlock(convId, step);
            }
            currentThinkingContent += event.content || '';
            updateStepInCurrentBlock(convId, currentThinkingId, { content: currentThinkingContent });
            break;

          case 'tool_start':
            if (currentThinkingId) {
              updateStepInCurrentBlock(convId, currentThinkingId, { status: 'completed' });
              currentThinkingId = null;
              currentThinkingContent = '';
            }
            if (currentToolId) {
              updateStepInCurrentBlock(convId, currentToolId, { status: 'completed' });
            }
            currentToolId = event.tool_id || generateUUID();
            const toolStep: ProcessStep = {
              id: currentToolId,
              type: 'tool_use',
              toolName: event.tool_name || 'tool',
              content: '',
              status: 'running',
              timestamp: new Date(),
            };
            addStepToCurrentBlock(convId, toolStep);
            break;

          case 'tool_input':
            if (currentToolId) {
              updateStepInCurrentBlock(convId, currentToolId, {
                content: event.content || '',
              });
            }
            break;

          case 'tool_use':
            if (currentToolId) {
              updateStepInCurrentBlock(convId, currentToolId, {
                content: event.content || '',
                status: 'completed',
              });
              currentToolId = null;
            }
            break;

          case 'tool_result':
            if (event.tool_id) {
              updateStepInCurrentBlock(convId, event.tool_id, {
                result: event.content || '',
                resultCount: event.result_count,
                status: 'completed',
              });
            }
            break;

          case 'references':
            references = event.documents || [];
            updateLastMessage(convId, { references });
            break;

          case 'error':
            appendTextToCurrentBlock(convId, `\n\n[Error] ${event.message}`);
            break;
        }
      }

      if (currentThinkingId) {
        updateStepInCurrentBlock(convId, currentThinkingId, { status: 'completed' });
      }
      if (currentToolId) {
        updateStepInCurrentBlock(convId, currentToolId, { status: 'completed' });
      }
    } catch {
      updateLastMessage(convId, {
        content: '[Error] Failed to process request.',
      });
    } finally {
      completeAllSteps(convId);
      setStreaming(false);
    }
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const handleFileClick = () => {
    setEstimateMode(true);
  };

  return (
    <div className="w-full">
      <div 
        className="flex items-end gap-2 p-3 border transition-all rounded-[1.5rem] relative"
        style={{
          backgroundColor: 'var(--bg-input)',
          borderColor: 'transparent', 
        }}
      >
        <button
          onClick={handleFileClick}
          className="p-2 rounded-full transition-colors hover:bg-white/10 text-white/50 hover:text-white mb-0.5"
          title="Attach file"
        >
          <Paperclip size={20} />
        </button>
        
        <textarea
          ref={textareaRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="메시지를 입력하세요..."
          disabled={isStreaming}
          rows={1}
          className="flex-1 resize-none bg-transparent outline-none text-base leading-relaxed py-2 max-h-[200px] text-white placeholder-white/50"
          style={{ minHeight: '24px' }}
        />
        
        <button
          onClick={isStreaming ? undefined : handleSubmit}
          disabled={!input.trim() && !isStreaming}
          className={`p-2 rounded-full transition-all mb-0.5 ${
            input.trim() || isStreaming 
              ? 'bg-white text-black' 
              : 'bg-transparent text-white/30 cursor-not-allowed'
          }`}
        >
          {isStreaming ? <Square size={18} fill="currentColor" /> : <Send size={18} />}
        </button>
      </div>
      <p className="text-xs text-white/40 text-center mt-3">
        AI는 실수할 수 있습니다. 중요한 정보는 확인하세요.
      </p>
    </div>
  );
}
