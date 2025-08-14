from typing import Optional, Dict, Any, List
from app.api.repositories import ConversationRepository
from utils.logging_info import get_logger


class ConversationService:
    """Service layer for conversation operations."""
    
    def __init__(self):
        self.conversation_repo = ConversationRepository()
        self.logger = get_logger()
    
    def create_conversation(self, user_id: str, title: str = "New Chat") -> Dict[str, Any]:
        """Create a new conversation for user."""
        try:
            conversation_id = self.conversation_repo.create_conversation(user_id, title)
            if conversation_id:
                return {
                    "success": True,
                    "conversation_id": conversation_id,
                    "message": "Conversation created successfully"
                }
            
            return {
                "success": False,
                "message": "Failed to create conversation"
            }
        except Exception as e:
            self.logger.error("Error in create_conversation service: %s", e)
            return {
                "success": False,
                "message": "Internal server error"
            }
    
    def get_user_conversations(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all conversations for a user."""
        try:
            return self.conversation_repo.find_by_user_id(user_id)
        except Exception as e:
            self.logger.error("Error in get_user_conversations service: %s", e)
            return []
    
    def get_conversation(self, conversation_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Get conversation by ID with user ownership validation."""
        try:
            return self.conversation_repo.find_by_user_and_id(conversation_id, user_id)
        except Exception as e:
            self.logger.error("Error in get_conversation service: %s", e)
            return None
    
    def delete_conversation(self, conversation_id: str, user_id: str) -> Dict[str, Any]:
        """Delete conversation with user ownership validation."""
        try:
            # First check if conversation exists and belongs to user
            conversation = self.conversation_repo.find_by_user_and_id(conversation_id, user_id)
            if not conversation:
                return {
                    "success": False,
                    "message": "Conversation not found or access denied"
                }
            
            # Delete the conversation
            success = self.conversation_repo.delete(conversation_id)
            if success:
                return {
                    "success": True,
                    "message": "Conversation deleted successfully"
                }
            
            return {
                "success": False,
                "message": "Failed to delete conversation"
            }
        except Exception as e:
            self.logger.error("Error in delete_conversation service: %s", e)
            return {
                "success": False,
                "message": "Internal server error"
            }
    
    def update_conversation_title(self, conversation_id: str, user_id: str, title: str) -> Dict[str, Any]:
        """Update conversation title with user ownership validation."""
        try:
            success = self.conversation_repo.update_title(conversation_id, user_id, title)
            if success:
                return {
                    "success": True,
                    "message": "Conversation title updated successfully"
                }
            
            return {
                "success": False,
                "message": "Failed to update conversation title or access denied"
            }
        except Exception as e:
            self.logger.error("Error in update_conversation_title service: %s", e)
            return {
                "success": False,
                "message": "Internal server error"
            }
    
    def update_conversation_exclude_ids(self, conversation_id: str, user_id: str, exclude_ids: List[str]) -> Dict[str, Any]:
        """Update conversation exclude_ids with user ownership validation."""
        try:
            success = self.conversation_repo.update_exclude_ids(conversation_id, user_id, exclude_ids)
            if success:
                return {
                    "success": True,
                    "message": "Conversation exclude_ids updated successfully"
                }
            
            return {
                "success": False,
                "message": "Failed to update conversation exclude_ids or access denied"
            }
        except Exception as e:
            self.logger.error("Error in update_conversation_exclude_ids service: %s", e)
            return {
                "success": False,
                "message": "Internal server error"
            }
