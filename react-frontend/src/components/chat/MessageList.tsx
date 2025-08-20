import React from 'react';
import { Message } from '../../types';

interface MessageListProps {
  messages: Message[];
  isLoading: boolean;
}

const MessageList: React.FC<MessageListProps> = ({ messages, isLoading }) => {
  // Ensure messages is always an array
  const messageList = Array.isArray(messages) ? messages : [];
  
  return (
    <div className="messages-container">
      {messageList.length === 0 ? (
        <div className="welcome-message">
          👋 Welcome to your Study Abroad Assistant!<br />
          I can help you find the perfect study program. Ask me about:
          <br /><br />
          • Programs in specific countries
          <br />
          • Specializations in your field of interest
          <br />
          • University requirements and costs
          <br />
          • Application guidance
          <br /><br />
          💡 <strong>Start typing below to begin a conversation!</strong>
        </div>
      ) : (
        <>
          {messageList.map((message) => (
            <div key={message._id} className={`message ${message.role}`}>
              <div className="message-content">
                {message.content}
              </div>
            </div>
          ))}
          {isLoading && (
            <div className="message assistant">
              <div className="message-content">
                <div className="loading">
                  <span className="typing-indicator"></span>
                  <span className="typing-indicator"></span>
                  <span className="typing-indicator"></span>
                  <span>AI is thinking...</span>
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
};

export default MessageList;
