import React from 'react';
import { Conversation } from '../../types';

interface SidebarProps {
  user: { email: string; username: string } | null;
  conversations: Conversation[];
  currentConversationId: string | null;
  onCreateNewChat: () => void;
  onSelectConversation: (conversationId: string) => void;
  onDeleteConversation: (conversationId: string) => void;
  canCreateNewChat: boolean;
}

const Sidebar: React.FC<SidebarProps> = ({
  user,
  conversations,
  currentConversationId,
  onCreateNewChat,
  onSelectConversation,
  onDeleteConversation,
  canCreateNewChat
}) => {
  return (
    <div className="sidebar">
      <div className="sidebar-header">
        <h2>Counselling Bot</h2>
      </div>
      
      <div className="sidebar-title">Study Abroad Bot</div>
      <div className="sidebar-subtitle">Your counselling assistant</div>
      {user && (
        <div className="user-info">Logged in as: {user.email}</div>
      )}

      <button
        className="new-chat-btn"
        onClick={onCreateNewChat}
        disabled={!canCreateNewChat}
        title={!canCreateNewChat ? "Send a message in current chat first" : ""}
      >
        + New Chat
        {!canCreateNewChat && (
          <div className="new-chat-btn-tooltip">
            Send a message in current chat first
          </div>
        )}
      </button>

      <div className="conversation-list">
        {conversations.map((conversation) => (
          <div
            key={conversation._id || `temp-${Math.random()}`}
            className={`conversation-item ${
              conversation._id === currentConversationId ? 'active' : ''
            }`}
            onClick={() => conversation._id && onSelectConversation(conversation._id)}
          >
            <div className="conversation-title">{conversation.title || 'Untitled Chat'}</div>
            <div className="conversation-preview">
              {conversation.created_at 
                ? new Date(conversation.created_at).toLocaleDateString()
                : 'Recently created'
              }
            </div>
            {conversation._id && (
              <button
                className="delete-btn"
                onClick={(e) => {
                  e.stopPropagation();
                  onDeleteConversation(conversation._id);
                }}
              >
                Delete
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};

export default Sidebar;
