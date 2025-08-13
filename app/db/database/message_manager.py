from .base_manager import BaseManager
from app.db.schemas.Message import Message
from bson import ObjectId
from datetime import datetime
from typing import List, Optional

class MessageManager(BaseManager):
    def __init__(self, db = None):
        super().__init__(db)
        self.messages = self.db.messages
        self.users = self.db.users
        self.conversations = self.db.conversations

    def send_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        langsmith_run_id: str = None,
        workflow_metadata: dict = None,
        summary: str = None
    ) -> str:
        """Add a message to a conversation."""

        if not self.conversations.find_one({"_id": ObjectId(conversation_id)}):
            raise ValueError(f"Conversation with ID {conversation_id} does not exist")
        
        message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            langsmith_run_id=langsmith_run_id,
            workflow_metadata=workflow_metadata,
            summary=summary
        )

        msg_dict = dict(message)
        try:    
            result = self.messages.insert_one(msg_dict)
            message_id = str(result.inserted_id)
            self.conversations.update_one(
                {"_id": ObjectId(conversation_id)},
                {
                    "$inc": {"message_count": 1},
                    "$set": {"last_message_timestamp": datetime.now()}
                }
            )
            
            # Only update title for user messages and if user_id is provided
            # if role == "user" and user_id:
            #     self.update_conversation_title(conversation_id, content, user_id)

            return {
                "success": True,
                "message_id": message_id,
                "content": content,
                "message": "Message sent successfully"
            }
        except Exception as e:  # Add proper exception handling
            self.logger.error(f"Error sending message: {e}")
            return {"success": False, "message": "Failed to send message"}

    def get_message_count(self, conversation_id: str) -> int:
        """Get total number of messages in a conversation."""
        return self.messages.count_documents({"conversation_id": conversation_id})

    def update_message_summary(self, message_id: str, summary: str) -> bool:
        """Update a message with its summary."""
        try:
            result = self.messages.update_one(
                {"_id": ObjectId(message_id)},
                {"$set": {"summary": summary, "updated_at": datetime.utcnow()}}
            )
            return result.modified_count > 0
        except Exception as e:
            self.logger.error(f"Error updating message summary: {e}")
            return False

    def update_message_content(self, message_id: str, content: str) -> bool:
        """Update a message with new content (e.g., rewritten query)."""
        try:
            result = self.messages.update_one(
                {"_id": ObjectId(message_id)},
                {"$set": {"content": content, "updated_at": datetime.utcnow()}}
            )
            return result.modified_count > 0
        except Exception as e:
            self.logger.error(f"Error updating message content: {e}")
            return False

    
