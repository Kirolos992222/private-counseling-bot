from typing import List, Optional, Dict, Any
from app.db.database.managers.base_manager import BaseManager
from .interfaces.base_repo import IBaseRepository
from bson import ObjectId


class MessageRepository(BaseManager, IBaseRepository):
    """MongoDB implementation of message repository."""
    
    def __init__(self, db=None):
        super().__init__(db)
        self.messages = self.db["messages"]
    
    # Base Repository Methods
    def find_by_id(self, entity_id: str) -> Optional[Dict[str, Any]]:
        """Find message by ID."""
        try:
            message = self.messages.find_one({"_id": ObjectId(entity_id)})
            if message:
                message["_id"] = str(message["_id"])
                message["conversation_id"] = str(message["conversation_id"])
            return message
        except Exception as e:
            self.logger.error(f"Error finding message by ID {entity_id}: {e}")
            return None
    
    def create(self, data: Dict[str, Any]) -> str:
        """Create new message and return ID."""
        try:
            # Convert conversation_id to ObjectId if it's a string
            if "conversation_id" in data and isinstance(data["conversation_id"], str):
                data["conversation_id"] = ObjectId(data["conversation_id"])
            
            result = self.messages.insert_one(data)
            return str(result.inserted_id)
        except Exception as e:
            self.logger.error(f"Error creating message: {e}")
            return None
    
    def update(self, entity_id: str, data: Dict[str, Any]) -> bool:
        """Update message by ID."""
        try:
            result = self.messages.update_one(
                {"_id": ObjectId(entity_id)}, 
                {"$set": data}
            )
            return result.modified_count > 0
        except Exception as e:
            self.logger.error(f"Error updating message {entity_id}: {e}")
            return False
    
    def delete(self, entity_id: str) -> bool:
        """Delete message by ID."""
        try:
            result = self.messages.delete_one({"_id": ObjectId(entity_id)})
            return result.deleted_count > 0
        except Exception as e:
            self.logger.error(f"Error deleting message {entity_id}: {e}")
            return False
    
    # Message-specific Methods
    def find_by_conversation_id(self, conversation_id: str) -> List[Dict[str, Any]]:
        """Get all messages for a conversation."""
        try:
            messages = list(self.messages.find(
                {"conversation_id": ObjectId(conversation_id)}
            ).sort("timestamp", 1))
            
            for msg in messages:
                msg["_id"] = str(msg["_id"])
                msg["conversation_id"] = str(msg["conversation_id"])
            
            return messages
        except Exception as e:
            self.logger.error(f"Error finding messages for conversation {conversation_id}: {e}")
            return []
    
    def create_message(self, conversation_id: str, role: str, content: str, 
                      langsmith_run_id: Optional[str] = None, 
                      workflow_metadata: Optional[Dict] = None,
                      summary: Optional[str] = None,
                      rewritten_query: Optional[str] = None) -> str:
        """Create new message with conversation context."""
        from datetime import datetime
        try:
            message_data = {
                "conversation_id": ObjectId(conversation_id),
                "role": role,
                "content": content,
                "timestamp": datetime.utcnow(),
                "langsmith_run_id": langsmith_run_id,
                "workflow_metadata": workflow_metadata or {},
                "summary": summary,
                "rewritten_query": rewritten_query
            }
            
            result = self.messages.insert_one(message_data)
            return str(result.inserted_id)
        except Exception as e:
            self.logger.error(f"Error creating message for conversation {conversation_id}: {e}")
            return None
    
    def update_content(self, message_id: str, content: str) -> bool:
        """Update message content."""
        try:
            result = self.messages.update_one(
                {"_id": ObjectId(message_id)},
                {"$set": {"content": content}}
            )
            return result.modified_count > 0
        except Exception as e:
            self.logger.error(f"Error updating message content {message_id}: {e}")
            return False
    
    def update_summary(self, message_id: str, summary: str) -> bool:
        """Update message summary."""
        try:
            result = self.messages.update_one(
                {"_id": ObjectId(message_id)},
                {"$set": {"summary": summary}}
            )
            return result.modified_count > 0
        except Exception as e:
            self.logger.error(f"Error updating message summary {message_id}: {e}")
            return False
    
    def update_rewritten_query(self, message_id: str, rewritten_query: str) -> bool:
        """Update message rewritten query."""
        try:
            result = self.messages.update_one(
                {"_id": ObjectId(message_id)},
                {"$set": {"rewritten_query": rewritten_query}}
            )
            return result.modified_count > 0
        except Exception as e:
            self.logger.error(f"Error updating message rewritten query {message_id}: {e}")
            return False
        
    def count_messages(self, conversation_id: str) -> int:
        return self.messages.count_documents({"conversation_id": ObjectId(conversation_id)})  
    