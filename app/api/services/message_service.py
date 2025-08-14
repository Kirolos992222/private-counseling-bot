from typing import Optional, Dict, Any, List
from app.api.repositories import MessageRepository, ConversationRepository
from utils.logging_info import get_logger


class MessageService:
    """Service layer for message operations."""
    
    def __init__(self):
        self.message_repo = MessageRepository()
        self.conversation_repo = ConversationRepository()
        self.logger = get_logger()
    
    def create_message(self, conversation_id: str, role: str, content: str,
                      langsmith_run_id: Optional[str] = None,
                      workflow_metadata: Optional[Dict] = None,
                      summary: Optional[str] = None) -> Dict[str, Any]:
        """Create a new message and increment conversation message count."""
        try:
            message_id = self.message_repo.create_message(
                conversation_id=conversation_id,
                role=role,
                content=content,
                langsmith_run_id=langsmith_run_id,
                workflow_metadata=workflow_metadata,
                summary=summary
            )
            
            if message_id:
                # Increment message count in conversation
                self.conversation_repo.increment_message_count(conversation_id)
                
                return {
                    "success": True,
                    "message_id": message_id,
                    "message": "Message created successfully"
                }
            
            return {
                "success": False,
                "message": "Failed to create message"
            }
        except Exception as e:
            self.logger.error("Error in create_message service: %s", e)
            return {
                "success": False,
                "message": "Internal server error"
            }
    
    def get_conversation_messages(self, conversation_id: str, user_id: str) -> List[Dict[str, Any]]:
        """Get all messages for a conversation with user ownership validation."""
        try:
            # First verify user owns this conversation
            conversation = self.conversation_repo.find_by_user_and_id(conversation_id, user_id)
            if not conversation:
                self.logger.warning("User %s attempted to access conversation %s without permission", user_id, conversation_id)
                return []
            
            # Get messages
            return self.message_repo.find_by_conversation_id(conversation_id)
        except Exception as e:
            self.logger.error("Error in get_conversation_messages service: %s", e)
            return []
    
    def update_message_content(self, message_id: str, content: str) -> Dict[str, Any]:
        """Update message content."""
        try:
            success = self.message_repo.update_content(message_id, content)
            if success:
                return {
                    "success": True,
                    "message": "Message content updated successfully"
                }
            
            return {
                "success": False,
                "message": "Failed to update message content"
            }
        except Exception as e:
            self.logger.error("Error in update_message_content service: %s", e)
            return {
                "success": False,
                "message": "Internal server error"
            }
    
    def update_message_summary(self, message_id: str, summary: str) -> Dict[str, Any]:
        """Update message summary."""
        try:
            success = self.message_repo.update_summary(message_id, summary)
            if success:
                return {
                    "success": True,
                    "message": "Message summary updated successfully"
                }
            
            return {
                "success": False,
                "message": "Failed to update message summary"
            }
        except Exception as e:
            self.logger.error("Error in update_message_summary service: %s", e)
            return {
                "success": False,
                "message": "Internal server error"
            }
    
    def get_message(self, message_id: str) -> Optional[Dict[str, Any]]:
        """Get message by ID."""
        try:
            return self.message_repo.find_by_id(message_id)
        except Exception as e:
            self.logger.error("Error in get_message service: %s", e)
            return None
