import { useState } from 'react';
import { SquarePen } from 'lucide-react';
import { useChatStore } from '../../stores/chatStore';
import { useEstimateStore } from '../../stores/estimateStore';
import NewChatAlert from '../Chat/NewChatAlert';

export default function Header() {
  const { createConversation, getCurrentConversation } = useChatStore();
  const { file, clearFile } = useEstimateStore();
  const [showAlert, setShowAlert] = useState(false);

  const conversation = getCurrentConversation();
  const hasMessages = conversation && conversation.messages.length > 0;
  const hasActiveFile = !!file;

  const handleNewChat = () => {
    if (hasActiveFile || hasMessages) {
      setShowAlert(true);
    } else {
      createConversation();
    }
  };

  const handleConfirmNewChat = () => {
    clearFile();
    createConversation();
    setShowAlert(false);
  };

  return (
    <>
      <header className="flex items-center justify-between px-4 py-3 bg-transparent absolute top-0 left-0 right-0 z-10">
        <div className="flex items-center gap-2">
          <button
            onClick={handleNewChat}
            className="p-2 rounded-lg hover:bg-white/5 transition-colors text-white/70 hover:text-white"
            title="New Chat"
          >
            <SquarePen size={20} />
          </button>
        </div>

        <div className="flex items-center gap-2" />
      </header>

      {showAlert && (
        <NewChatAlert 
          onConfirm={handleConfirmNewChat}
          onCancel={() => setShowAlert(false)}
        />
      )}
    </>
  );
}
