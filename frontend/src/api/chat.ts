import type { ChatStreamEvent, Model, Message } from '../types';

const API_BASE = import.meta.env.VITE_API_URL || '/api';

interface ChatHistory {
  role: string;
  content: string;
}

export async function* chatStream(
  message: string,
  conversationId?: string,
  messages?: Message[]
): AsyncGenerator<ChatStreamEvent> {
  const history: ChatHistory[] | undefined = messages
    ?.slice(-10)
    .map(m => ({ role: m.role, content: m.content }));

  const response = await fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      message,
      conversation_id: conversationId,
      history: history?.length ? history : undefined,
    }),
  });

  if (!response.ok) {
    throw new Error(`Chat request failed: ${response.status}`);
  }

  const reader = response.body?.getReader();
  if (!reader) {
    throw new Error('No response body');
  }

  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop() || '';

    for (const line of lines) {
      if (line.startsWith('data: ')) {
        const data = line.slice(6);
        try {
          const event: ChatStreamEvent = JSON.parse(data);
          yield event;
        } catch {}
      }
    }
  }
}

export async function fetchModels(): Promise<Model[]> {
  const response = await fetch(`${API_BASE}/models`);
  if (!response.ok) {
    throw new Error(`Failed to fetch models: ${response.status}`);
  }
  const data = await response.json();
  return data.models;
}
