import { useEffect } from 'react';
import { useChatStore } from './stores/chatStore';
import { fetchModels } from './api/chat';
import Header from './components/Header/Header';
import ChatArea from './components/Chat/ChatArea';

export default function App() {
  const { setModels, conversations, createConversation } = useChatStore();

  useEffect(() => {
    fetchModels().then(setModels).catch(() => {});
    if (conversations.length === 0) {
      createConversation();
    }
  }, []);

  return (
    <div
      className="relative h-screen overflow-hidden"
      style={{ backgroundColor: 'var(--bg-primary)' }}
    >
      <div className="flex flex-col h-full">
        <Header />
        <main className="flex-1 flex flex-col min-w-0 overflow-hidden relative">
          <ChatArea />
        </main>
      </div>
    </div>
  );
}
