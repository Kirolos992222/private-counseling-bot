import React from 'react';
import Sidebar from './Sidebar';
import MessageList from './MessageList';
import MessageInput from './MessageInput';
import { Conversation, Message } from '../../types';

interface ChatInterfaceProps {
  user: { email: string; username: string } | null;
  conversations: Conversation[];
  currentConversation: Conversation | null;
  messages: Message[];
  isLoading: boolean;
  onCreateNewChat: () => void;
  onSelectConversation: (conversationId: string) => void;
  onDeleteConversation: (conversationId: string) => void;
  onSendMessage: (content: string) => void;
  canCreateNewChat: boolean;
}

const ChatInterface: React.FC<ChatInterfaceProps> = ({
  user,
  conversations,
  currentConversation,
  messages,
  isLoading,
  onCreateNewChat,
  onSelectConversation,
  onDeleteConversation,
  onSendMessage,
  canCreateNewChat
}) => {
  return (
    <div className="chat-container">
      <Sidebar
        user={user}
        conversations={conversations}
        currentConversationId={currentConversation?._id || null}
        onCreateNewChat={onCreateNewChat}
        onSelectConversation={onSelectConversation}
        onDeleteConversation={onDeleteConversation}
        canCreateNewChat={canCreateNewChat}
      />

      <div className="chat-area">
        <div className="chat-header">
          <div className="chat-title">
            {currentConversation?.title || 'Setting up your session...'}
          </div>
        </div>

        <MessageList messages={messages} isLoading={isLoading} />

        <MessageInput
          onSendMessage={onSendMessage}
          isLoading={isLoading}
          disabled={!currentConversation}
        />
      </div>
    </div>
  );
};

export default ChatInterface;
