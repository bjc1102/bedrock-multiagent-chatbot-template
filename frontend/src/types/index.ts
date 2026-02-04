/**
 * 채팅 관련 타입 정의.
 */

export type ProcessStepType = 'thinking' | 'tool_use';
export type ProcessStepStatus = 'running' | 'completed' | 'error';

export interface ProcessStep {
  id: string;
  type: ProcessStepType;
  toolName?: string;
  content: string;
  result?: string;
  resultCount?: number;
  status: ProcessStepStatus;
  timestamp: Date;
}

export interface ContentBlock {
  id: string;
  steps: ProcessStep[];
  text: string;
}

export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  contentBlocks?: ContentBlock[];
  processSteps?: ProcessStep[];
  references?: Reference[];
  timestamp: Date;
}

export interface Reference {
  uri: string;
  content: string;
}

export interface Conversation {
  id: string;
  title: string;
  messages: Message[];
  modelId: string;
  createdAt: Date;
  updatedAt: Date;
}

export interface Model {
  id: string;
  name: string;
  provider: string;
  description?: string;
}

export interface ChatStreamEvent {
  type: 'text' | 'text_block_end' | 'thinking' | 'references' | 'tool_use' | 'tool_start' | 'tool_input' | 'tool_result' | 'metadata' | 'done' | 'error';
  content?: string;
  documents?: Reference[];
  tool_name?: string;
  tool_id?: string;
  result_count?: number;
  status?: string;
  message?: string;
  usage?: {
    input_tokens: number;
    output_tokens: number;
  };
}
