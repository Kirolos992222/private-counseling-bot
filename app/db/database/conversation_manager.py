from .base_manager import BaseManager
from pymongo.database import Database
from app.db.schemas.Conversation import Conversation
from typing import List, Optional
from bson import ObjectId


class ConversationManager(BaseManager):
    def __init__(self, db: Database = None):
        super().__init__(db)
        self.conversations = self.db.conversations
        self.messages = self.db.messages
        self.users = self.db.users

    def create_conversation(self, user_id: str, title: str = None) -> str:
        """Create a new conversation and return conversation_id."""
        if title is None:
            title = "New Conversation"

        conversation = Conversation(user_id=user_id, title=title)
        conv_dict = dict(conversation)
        result = self.conversations.insert_one(conv_dict)
        return str(result.inserted_id)

    def get_conversation(self, conversation_id: str, user_id: str) -> Optional[dict]:
        """Get conversation by ID."""
        try:
            conv_data = self.conversations.find_one({"_id": ObjectId(conversation_id), "user_id": user_id})

            if conv_data:
                conv_data["_id"] = str(conv_data["_id"])
                return conv_data
            return None
        except Exception as e:
            self.logger.error(f"Error getting conversation for user {e}")
            return None

    def get_user_conversations(
        self, user_id: str
    ) -> List[dict]:
        """Get all conversations for a user, sorted by most recent."""
        try:
            conversations = (
                list(self.conversations.find({"user_id": user_id})
                .sort("created_at", -1))
            )
            for conv in conversations:
                conv["_id"] = str(conv["_id"])
            return conversations
        except Exception as e:
            self.logger.error(f"Error getting conversation {e}")
            return []

    def update_conversation_title(self, conversation_id: str, user_id: str, title: str) -> bool:
        """Update conversation title."""
        try:
            result = self.conversations.update_one(
                {"_id": ObjectId(conversation_id), "user_id": user_id},
                {"$set": {"title": title}}
            )
            return result.modified_count > 0
        except Exception as e:
            self.logger.error(f"Error updating conversation title: {e}")
            return False

    def update_conversation_exclude_ids(self, conversation_id: str, user_id: str, exclude_ids: List[str]) -> bool:
        """Update conversation exclude_ids."""
        try:
            result = self.conversations.update_one(
                {"_id": ObjectId(conversation_id), "user_id": user_id},
                {"$set": {"exclude_ids": exclude_ids}}
            )
            return result.modified_count > 0
        except Exception as e:
            self.logger.error(f"Error updating conversation exclude_ids: {e}")
            return False
        

    def delete_conversation(self, conversation_id: str, user_id: str) -> bool:
        """Delete a conversation and all its messages."""
        try:
            conv = self.get_conversation(conversation_id, user_id)
            if not conv:
                self.logger.error(f"Conversation {conversation_id} not found for user {user_id}")  # Use logger instead of print
                return False
            
            self.logger.info(f"Deleting conversation {conversation_id} for user {user_id}")  # Use logger
            
            message_result = self.messages.delete_many({"conversation_id": conversation_id})
            self.logger.info(f"Deleted {message_result.deleted_count} messages")  # Use logger

            result = self.conversations.delete_one({
                "_id": ObjectId(conversation_id), 
                "user_id": user_id
            })
            
            success = result.deleted_count > 0
            
            if success:
                self.logger.info(f"Successfully deleted conversation {conversation_id}")  # Use logger
            else:
                self.logger.error(f"Failed to delete conversation {conversation_id}")  # Use logger
                
            return success
        except Exception as e:
            self.logger.error(f"Error deleting conversation {conversation_id}: {e}")  # Use logger
            return False
