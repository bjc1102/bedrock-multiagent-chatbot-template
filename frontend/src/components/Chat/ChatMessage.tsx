import { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeHighlight from 'rehype-highlight';
import { ChevronDown, ChevronRight, Copy, Check, FileText, Brain, Search, Loader2 } from 'lucide-react';
import type { Message, ProcessStep, ContentBlock } from '../../types';

interface Props {
  message: Message;
}

export default function ChatMessage({ message }: Props) {
  const isUser = message.role === 'user';

  return (
    <div className="w-full text-base md:text-base leading-relaxed">
      {isUser ? (
        <UserMessage content={message.content} />
      ) : (
        <AssistantMessage message={message} />
      )}
    </div>
  );
}

function UserMessage({ content }: { content: string }) {
  return (
    <div className="flex justify-end mb-6">
      <div className="max-w-[85%] sm:max-w-[75%] px-5 py-3 rounded-3xl bg-[var(--bg-message-user)] text-[var(--text-primary)]">
        <p className="whitespace-pre-wrap">{content}</p>
      </div>
    </div>
  );
}

function AssistantMessage({ message }: { message: Message }) {
  const hasContentBlocks = message.contentBlocks && message.contentBlocks.length > 0;
  const hasAnyContent = hasContentBlocks || message.content || (message.processSteps && message.processSteps.length > 0);

  return (
    <div className="mb-6 text-[var(--text-primary)]">
      {hasContentBlocks ? (
        message.contentBlocks!.map((block) => (
          <ContentBlockView key={block.id} block={block} />
        ))
      ) : (
        <>
          {message.processSteps && message.processSteps.length > 0 && (
            <ProcessStepsBlock steps={message.processSteps} />
          )}
          {message.content && (
            <MarkdownContent content={message.content} />
          )}
        </>
      )}

      {!hasAnyContent && (
        <div className="flex gap-1 items-center h-6">
          <div className="w-2 h-2 rounded-full bg-white/50 animate-bounce" style={{ animationDelay: '0s' }} />
          <div className="w-2 h-2 rounded-full bg-white/50 animate-bounce" style={{ animationDelay: '0.2s' }} />
          <div className="w-2 h-2 rounded-full bg-white/50 animate-bounce" style={{ animationDelay: '0.4s' }} />
        </div>
      )}

      {message.references && message.references.length > 0 && (
        <ReferencesBlock references={message.references} />
      )}
    </div>
  );
}

function ContentBlockView({ block }: { block: ContentBlock }) {
  const hasSteps = block.steps.length > 0;
  const hasText = block.text.length > 0;

  return (
    <div className="content-block">
      {hasSteps && (
        <ProcessStepsBlock steps={block.steps} />
      )}
      {hasText && (
        <MarkdownContent content={block.text} />
      )}
    </div>
  );
}

function MarkdownContent({ content }: { content: string }) {
  return (
    <div className="prose prose-invert max-w-none [&>*:first-child]:mt-0">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[rehypeHighlight]}
        components={{
          code: CodeBlock,
          table: ({ children }) => (
            <div className="overflow-x-auto my-4">
              <table className="min-w-full border-collapse border border-white/20">
                {children}
              </table>
            </div>
          ),
          thead: ({ children }) => (
            <thead className="bg-white/10">{children}</thead>
          ),
          th: ({ children }) => (
            <th className="border border-white/20 px-3 py-2 text-left text-sm font-semibold">
              {children}
            </th>
          ),
          td: ({ children }) => (
            <td className="border border-white/20 px-3 py-2 text-sm">
              {children}
            </td>
          ),
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}

function ProcessStepsBlock({ steps }: { steps: ProcessStep[] }) {
  const [isOpen, setIsOpen] = useState(false);
  const isRunning = steps.some((s) => s.status === 'running');

  return (
    <div className="mb-4">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-2 text-sm text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition-colors"
      >
        {isOpen ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
        <span className="font-medium">
          {isRunning ? '처리 중' : `${steps.length}개 단계 수행됨`}
        </span>
        {isRunning && <Loader2 size={14} className="animate-spin" />}
      </button>

      {!isOpen && (
        <div className="flex flex-wrap gap-1.5 mt-2 ml-6">
          {steps.map((step) => (
            <StepTag key={step.id} step={step} />
          ))}
        </div>
      )}

      {isOpen && (
        <div className="mt-3 space-y-2">
          {steps.map((step) => (
            <StepItem key={step.id} step={step} />
          ))}
        </div>
      )}
    </div>
  );
}

function StepTag({ step }: { step: ProcessStep }) {
  const isThinking = step.type === 'thinking';
  const label = isThinking ? 'thinking' : step.toolName || 'tool';

  return (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs bg-white/5 text-[var(--text-secondary)]">
      {isThinking ? <Brain size={12} /> : <Search size={12} />}
      {label}
      {step.status === 'running' && <Loader2 size={10} className="animate-spin" />}
    </span>
  );
}

function StepItem({ step }: { step: ProcessStep }) {
  const isThinking = step.type === 'thinking';
  const [showResult, setShowResult] = useState(false);

  const formatToolInput = (content: string) => {
    try {
      const parsed = JSON.parse(content.replace(/'/g, '"'));
      if (parsed.text) return `"${parsed.text}"`;
      return content;
    } catch {
      return content;
    }
  };

  return (
    <div className="pl-4 border-l-2 border-[var(--border-color)] text-sm">
      <div className="flex items-center gap-2 text-[var(--text-secondary)] mb-1">
        {isThinking ? <Brain size={14} /> : <Search size={14} />}
        <span className="font-medium">
          {isThinking ? 'Thinking' : step.toolName}
        </span>
        {step.resultCount !== undefined && step.resultCount > 0 && (
          <span className="text-xs text-[var(--text-tertiary)]">
            결과 {step.resultCount}개
          </span>
        )}
        {step.status === 'running' && <Loader2 size={12} className="animate-spin" />}
      </div>

      {isThinking ? (
        <div className="text-[var(--text-secondary)] whitespace-pre-wrap line-clamp-3">
          {step.content}
        </div>
      ) : (
        <div className="text-[var(--text-secondary)]">
          {formatToolInput(step.content)}
        </div>
      )}

      {step.result && (
        <div className="mt-2">
          <button
            onClick={() => setShowResult(!showResult)}
            className="flex items-center gap-1 text-xs text-[var(--text-tertiary)] hover:text-[var(--text-secondary)] transition-colors"
          >
            {showResult ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
            <span>수행 결과</span>
          </button>
          {showResult && (
            <div className="mt-2 p-3 rounded-lg bg-white/5 text-xs text-[var(--text-secondary)] whitespace-pre-wrap max-h-48 overflow-y-auto">
              {step.result}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function CodeBlock({
  className,
  children,
  ...props
}: React.HTMLAttributes<HTMLElement> & { children?: React.ReactNode }) {
  const [copied, setCopied] = useState(false);
  const isInline = !className;

  if (isInline) {
    return (
      <code
        className="px-1.5 py-0.5 rounded text-sm font-mono bg-white/10 text-[var(--text-primary)]"
        {...props}
      >
        {children}
      </code>
    );
  }

  const handleCopy = () => {
    const text = String(children).replace(/\n$/, '');
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="relative my-4 rounded-md overflow-hidden bg-[#1e1e1e] border border-white/10">
      <div className="flex items-center justify-between px-4 py-2 bg-white/5 text-xs text-gray-400">
        <span className="font-mono">{className?.replace('language-', '') || 'text'}</span>
        <button
          onClick={handleCopy}
          className="flex items-center gap-1.5 hover:text-white transition-colors"
        >
          {copied ? (
            <>
              <Check size={14} />
              <span>Copied!</span>
            </>
          ) : (
            <>
              <Copy size={14} />
              <span>Copy</span>
            </>
          )}
        </button>
      </div>
      <div className="p-4 overflow-x-auto">
        <code className={`${className} block font-mono text-sm`} {...props}>
          {children}
        </code>
      </div>
    </div>
  );
}

function ReferencesBlock({ references }: { references: Message['references'] }) {
  const [isOpen, setIsOpen] = useState(true);

  return (
    <div className="mt-4 pt-4 border-t border-[var(--border-color)]">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="flex items-center gap-2 text-sm text-[var(--text-secondary)] hover:opacity-80"
      >
        <FileText size={14} />
        <span>References ({references?.length})</span>
        {isOpen ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
      </button>

      {isOpen && (
        <div className="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-2">
          {references?.map((ref, idx) => (
            <div
              key={idx}
              className="text-xs p-3 rounded-xl bg-[var(--bg-secondary)] border border-[var(--border-color)] hover:bg-white/5 transition-colors"
            >
              <div className="font-medium truncate mb-1 text-[var(--text-primary)]">
                {ref.uri.split('/').pop()}
              </div>
              <div className="line-clamp-2 text-[var(--text-secondary)]">
                {ref.content}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
