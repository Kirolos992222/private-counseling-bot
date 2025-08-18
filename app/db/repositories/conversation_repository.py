from typing import List, Optional, Dict, Any
from app.db.database.managers.base_manager import BaseManager
from .interfaces.base_repo import IBaseRepository
from bson import ObjectId


class ConversationRepository(BaseManager, IBaseRepository):
    """MongoDB implementation of conversation repository."""
    
    def __init__(self, db=None):
        super().__init__(db)
        self.conversations = self.db["conversations"]

    # Base Repository Methods
    def find_by_id(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """Find conversation by ID."""
        try:
            conversation = self.conversations.find_one({"_id": ObjectId(entity_id)})
            if conversation:
                conversation["_id"] = str(conversation["_id"])
                conversation["user_id"] = str(conversation["user_id"])
            return conversation
        except Exception as e:
            self.logger.error(f"Error finding conversation by ID {entity_id}: {e}")
            return None
    
    def create(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Create new conversation and return structured result."""
        from datetime import datetime
        try:
            # Add required fields if not present
            if "created_at" not in data:
                data["created_at"] = datetime.utcnow()
            if "updated_at" not in data:
                data["updated_at"] = datetime.utcnow()
            if "message_count" not in data:
                data["message_count"] = 0
            if "exclude_ids" not in data:
                data["exclude_ids"] = []
            
            # Convert user_id to ObjectId if it's a string
            if "user_id" in data and isinstance(data["user_id"], str):
                data["user_id"] = ObjectId(data["user_id"])
            
            result = self.conversations.insert_one(data)
            return {
                "success": True,
                "conversation_id": str(result.inserted_id),
                "message": "Conversation created successfully"
            }
        except Exception as e:
            self.logger.error(f"Error creating conversation: {e}")
            return {
                "success": False,
                "conversation_id": None,
                "message": f"Error creating conversation: {str(e)}"
            }
    
    def update(self, entity_id: str, data: Dict[str, Any]) -> bool:
        """Update conversation by ID."""
        try:
            result = self.conversations.update_one(
                {"_id": ObjectId(entity_id)}, 
                {"$set": data}
            )
            return result.modified_count > 0
        except Exception as e:
            self.logger.error(f"Error updating conversation {entity_id}: {e}")
            return False
    
    def delete(self, entity_id: str) -> bool:
        """Delete conversation by ID."""
        try:
            result = self.conversations.delete_one({"_id": ObjectId(entity_id)})
            return result.deleted_count > 0
        except Exception as e:
            self.logger.error(f"Error deleting conversation {entity_id}: {e}")
            return False
    
    # Conversation-specific Methods
    def find_conversations(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all conversations for a user."""
        try:
            conversations = list(self.conversations.find(
                {"user_id": ObjectId(user_id)}
            ).sort("created_at", -1))
            
            for conv in conversations:
                conv["_id"] = str(conv["_id"])
                conv["user_id"] = str(conv["user_id"])
            
            return conversations
        except Exception as e:
            self.logger.error(f"Error finding conversations for user {user_id}: {e}")
            return []
    
    def find_by_user_and_id(self, conversation_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Get conversation by ID for specific user (with ownership validation)."""
        try:
            conversation = self.conversations.find_one({
                "_id": ObjectId(conversation_id),
                "user_id": ObjectId(user_id)
            })
            
            if conversation:
                conversation["_id"] = str(conversation["_id"])
                conversation["user_id"] = str(conversation["user_id"])
            
            return conversation
        except Exception as e:
            self.logger.error(f"Error finding conversation {conversation_id} for user {user_id}: {e}")
            return None
    
    def create_conversation(self, user_id: str, title: str) -> str:
        """Create new conversation for user with title."""
        from datetime import datetime
        try:
            conversation_data = {
                "user_id": ObjectId(user_id),
                "title": title,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
                "message_count": 0,
                "exclude_ids": []
            }
            
            result = self.conversations.insert_one(conversation_data)
            return str(result.inserted_id)
        except Exception as e:
            self.logger.error(f"Error creating conversation for user {user_id}: {e}")
            return None
    
    def update_title(self, conversation_id: str, user_id: str, title: str) -> bool:
        """Update conversation title with ownership validation."""
        from datetime import datetime
        try:
            result = self.conversations.update_one(
                {
                    "_id": ObjectId(conversation_id),
                    "user_id": ObjectId(user_id)
                },
                {
                    "$set": {
                        "title": title,
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            return result.modified_count > 0
        except Exception as e:
            self.logger.error(f"Error updating conversation title {conversation_id}: {e}")
            return False
    
    def update_exclude_ids(self, conversation_id: str, user_id: str, exclude_ids: List[str]) -> bool:
        """Update conversation exclude_ids with ownership validation."""
        from datetime import datetime
        try:
            result = self.conversations.update_one(
                {
                    "_id": ObjectId(conversation_id),
                    "user_id": ObjectId(user_id)
                },
                {
                    "$set": {
                        "exclude_ids": exclude_ids,
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            return result.modified_count > 0
        except Exception as e:
            self.logger.error(f"Error updating conversation exclude_ids {conversation_id}: {e}")
            return False
    
    def increment_message_count(self, conversation_id: str) -> bool:
        """Increment message count for conversation."""
        from datetime import datetime
        try:
            result = self.conversations.update_one(
                {"_id": ObjectId(conversation_id)},
                {
                    "$inc": {"message_count": 1},
                    "$set": {"updated_at": datetime.utcnow()}
                }
            )
            return result.modified_count > 0
        except Exception as e:
            self.logger.error(f"Error incrementing message count for conversation {conversation_id}: {e}")
            return False
