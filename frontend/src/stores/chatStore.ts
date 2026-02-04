/**
 * 채팅 상태 관리 (Zustand).
 */

import { create } from 'zustand';
import type { Conversation, Message, Model, ProcessStep } from '../types';
import { generateUUID } from '../utils/uuid';

const DEFAULT_MODEL_ID = import.meta.env.VITE_DEFAULT_MODEL_ID || 'global.anthropic.claude-sonnet-4-5-20250929-v1:0';

interface ChatState {
  conversations: Conversation[];
  currentConversationId: string | null;
  models: Model[];
  selectedModelId: string;
  isLoading: boolean;
  isStreaming: boolean;

  createConversation: () => string;
  deleteConversation: (id: string) => void;
  setCurrentConversation: (id: string) => void;
  addMessage: (conversationId: string, message: Message) => void;
  updateLastMessage: (conversationId: string, update: Partial<Message>) => void;
  addProcessStep: (conversationId: string, step: ProcessStep) => void;
  updateProcessStep: (conversationId: string, stepId: string, update: Partial<ProcessStep>) => void;
  ensureContentBlock: (conversationId: string) => void;
  startNewContentBlock: (conversationId: string) => void;
  addStepToCurrentBlock: (conversationId: string, step: ProcessStep) => void;
  updateStepInCurrentBlock: (conversationId: string, stepId: string, update: Partial<ProcessStep>) => void;
  appendTextToCurrentBlock: (conversationId: string, text: string) => void;
  completeAllSteps: (conversationId: string) => void;
  setModels: (models: Model[]) => void;
  setSelectedModel: (modelId: string) => void;
  setLoading: (loading: boolean) => void;
  setStreaming: (streaming: boolean) => void;
  getCurrentConversation: () => Conversation | undefined;
}

export const useChatStore = create<ChatState>((set, get) => ({
  conversations: [],
  currentConversationId: null,
  models: [],
  selectedModelId: DEFAULT_MODEL_ID,
  isLoading: false,
  isStreaming: false,

  createConversation: () => {
    const id = generateUUID();
    const newConversation: Conversation = {
      id,
      title: '새 대화',
      messages: [],
      modelId: get().selectedModelId,
      createdAt: new Date(),
      updatedAt: new Date(),
    };

    set((state) => ({
      conversations: [newConversation, ...state.conversations],
      currentConversationId: id,
    }));

    return id;
  },

  deleteConversation: (id) => {
    set((state) => {
      const newConversations = state.conversations.filter((c) => c.id !== id);
      const newCurrentId =
        state.currentConversationId === id
          ? newConversations[0]?.id || null
          : state.currentConversationId;

      return {
        conversations: newConversations,
        currentConversationId: newCurrentId,
      };
    });
  },

  setCurrentConversation: (id) => {
    set({ currentConversationId: id });
  },

  addMessage: (conversationId, message) => {
    set((state) => ({
      conversations: state.conversations.map((conv) =>
        conv.id === conversationId
          ? {
              ...conv,
              messages: [...conv.messages, message],
              updatedAt: new Date(),
              title:
                conv.messages.length === 0 && message.role === 'user'
                  ? message.content.slice(0, 30) + (message.content.length > 30 ? '...' : '')
                  : conv.title,
            }
          : conv
      ),
    }));
  },

  updateLastMessage: (conversationId, update) => {
    set((state) => ({
      conversations: state.conversations.map((conv) =>
        conv.id === conversationId
          ? {
              ...conv,
              messages: conv.messages.map((msg, idx) =>
                idx === conv.messages.length - 1 ? { ...msg, ...update } : msg
              ),
            }
          : conv
      ),
    }));
  },

  addProcessStep: (conversationId, step) => {
    set((state) => ({
      conversations: state.conversations.map((conv) =>
        conv.id === conversationId
          ? {
              ...conv,
              messages: conv.messages.map((msg, idx) =>
                idx === conv.messages.length - 1
                  ? { ...msg, processSteps: [...(msg.processSteps || []), step] }
                  : msg
              ),
            }
          : conv
      ),
    }));
  },

  updateProcessStep: (conversationId, stepId, update) => {
    set((state) => ({
      conversations: state.conversations.map((conv) =>
        conv.id === conversationId
          ? {
              ...conv,
              messages: conv.messages.map((msg, idx) =>
                idx === conv.messages.length - 1
                  ? {
                      ...msg,
                      processSteps: msg.processSteps?.map((step) =>
                        step.id === stepId ? { ...step, ...update } : step
                      ),
                    }
                  : msg
              ),
            }
          : conv
      ),
    }));
  },

  ensureContentBlock: (conversationId) => {
    set((state) => ({
      conversations: state.conversations.map((conv) =>
        conv.id === conversationId
          ? {
              ...conv,
              messages: conv.messages.map((msg, idx) =>
                idx === conv.messages.length - 1 && msg.role === 'assistant'
                  ? {
                      ...msg,
                      contentBlocks: msg.contentBlocks?.length
                        ? msg.contentBlocks
                        : [{ id: generateUUID(), steps: [], text: '' }],
                    }
                  : msg
              ),
            }
          : conv
      ),
    }));
  },

  startNewContentBlock: (conversationId) => {
    set((state) => ({
      conversations: state.conversations.map((conv) =>
        conv.id === conversationId
          ? {
              ...conv,
              messages: conv.messages.map((msg, idx) =>
                idx === conv.messages.length - 1 && msg.role === 'assistant'
                  ? {
                      ...msg,
                      contentBlocks: [
                        ...(msg.contentBlocks || []),
                        { id: generateUUID(), steps: [], text: '' },
                      ],
                    }
                  : msg
              ),
            }
          : conv
      ),
    }));
  },

  addStepToCurrentBlock: (conversationId, step) => {
    get().ensureContentBlock(conversationId);
    set((state) => ({
      conversations: state.conversations.map((conv) =>
        conv.id === conversationId
          ? {
              ...conv,
              messages: conv.messages.map((msg, idx) =>
                idx === conv.messages.length - 1 && msg.role === 'assistant'
                  ? {
                      ...msg,
                      contentBlocks: msg.contentBlocks?.map((block, blockIdx) =>
                        blockIdx === (msg.contentBlocks?.length || 0) - 1
                          ? { ...block, steps: [...block.steps, step] }
                          : block
                      ),
                    }
                  : msg
              ),
            }
          : conv
      ),
    }));
  },

  updateStepInCurrentBlock: (conversationId, stepId, update) => {
    set((state) => ({
      conversations: state.conversations.map((conv) =>
        conv.id === conversationId
          ? {
              ...conv,
              messages: conv.messages.map((msg, idx) =>
                idx === conv.messages.length - 1 && msg.role === 'assistant'
                  ? {
                      ...msg,
                      contentBlocks: msg.contentBlocks?.map((block) => ({
                        ...block,
                        steps: block.steps.map((step) =>
                          step.id === stepId ? { ...step, ...update } : step
                        ),
                      })),
                    }
                  : msg
              ),
            }
          : conv
      ),
    }));
  },

  completeAllSteps: (conversationId) => {
    set((state) => ({
      conversations: state.conversations.map((conv) =>
        conv.id === conversationId
          ? {
              ...conv,
              messages: conv.messages.map((msg, idx) =>
                idx === conv.messages.length - 1 && msg.role === 'assistant'
                  ? {
                      ...msg,
                      contentBlocks: msg.contentBlocks?.map((block) => ({
                        ...block,
                        steps: block.steps.map((step) =>
                          step.status === 'running'
                            ? { ...step, status: 'completed' as const }
                            : step
                        ),
                      })),
                    }
                  : msg
              ),
            }
          : conv
      ),
    }));
  },

  appendTextToCurrentBlock: (conversationId, text) => {
    get().ensureContentBlock(conversationId);
    set((state) => ({
      conversations: state.conversations.map((conv) =>
        conv.id === conversationId
          ? {
              ...conv,
              messages: conv.messages.map((msg, idx) =>
                idx === conv.messages.length - 1 && msg.role === 'assistant'
                  ? {
                      ...msg,
                      contentBlocks: msg.contentBlocks?.map((block, blockIdx) =>
                        blockIdx === (msg.contentBlocks?.length || 0) - 1
                          ? { ...block, text: block.text + text }
                          : block
                      ),
                      // 하위 호환: content에도 추가
                      content: (msg.content || '') + text,
                    }
                  : msg
              ),
            }
          : conv
      ),
    }));
  },

  setModels: (models) => {
    set({ models });
  },

  setSelectedModel: (modelId) => {
    set({ selectedModelId: modelId });
  },

  setLoading: (loading) => {
    set({ isLoading: loading });
  },

  setStreaming: (streaming) => {
    set({ isStreaming: streaming });
  },

  getCurrentConversation: () => {
    const state = get();
    return state.conversations.find((c) => c.id === state.currentConversationId);
  },
}));
