from typing import Optional, Dict, Any, List
from app.api.repositories import FeedbackRepository, ConversationRepository, UserRepository
from utils.logging_info import get_logger


class FeedbackService:
    """Service layer for feedback operations."""
    
    def __init__(self):
        self.feedback_repo = FeedbackRepository()
        self.conversation_repo = ConversationRepository()
        self.user_repo = UserRepository()
        self.logger = get_logger()
    
    def create_feedback(
        self, 
        user_email: str, 
        conversation_id: str, 
        rating: int,
        comment: Optional[str] = None,
        message_id: Optional[str] = None,
        langsmith_run_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create feedback with user and conversation validation."""
        try:
            # Get user
            user = self.user_repo.find_by_email(user_email)
            if not user:
                return {
                    "success": False,
                    "message": "User not found"
                }
            
            # Verify conversation ownership
            conversation = self.conversation_repo.find_by_user_and_id(conversation_id, user["_id"])
            if not conversation:
                return {
                    "success": False,
                    "message": "Conversation not found or access denied"
                }
            
            # Create feedback
            feedback_id = self.feedback_repo.create_feedback(
                user_id=user["_id"],
                conversation_id=conversation_id,
                rating=rating,
                user_name=user.get("username", "Unknown"),
                comment=comment,
                message_id=message_id,
                langsmith_run_id=langsmith_run_id
            )
            
            if feedback_id:
                return {
                    "success": True,
                    "feedback_id": feedback_id,
                    "message": "Feedback submitted successfully"
                }
            
            return {
                "success": False,
                "message": "Failed to create feedback"
            }
        except Exception as e:
            self.logger.error("Error in create_feedback service: %s", e)
            return {
                "success": False,
                "message": "Internal server error"
            }
    
    def get_conversation_feedback(self, conversation_id: str, user_email: str) -> List[Dict[str, Any]]:
        """Get all feedback for a conversation with user ownership validation."""
        try:
            # Get user
            user = self.user_repo.find_by_email(user_email)
            if not user:
                self.logger.warning("User not found for email: %s", user_email)
                return []
            
            # Verify conversation ownership
            conversation = self.conversation_repo.find_by_user_and_id(conversation_id, user["_id"])
            if not conversation:
                self.logger.warning("User %s attempted to access conversation %s feedback without permission", 
                                  user["_id"], conversation_id)
                return []
            
            # Get feedback
            return self.feedback_repo.find_by_conversation_id(conversation_id)
        except Exception as e:
            self.logger.error("Error in get_conversation_feedback service: %s", e)
            return []
    
    def get_user_feedback(self, user_email: str) -> List[Dict[str, Any]]:
        """Get all feedback by user."""
        try:
            user = self.user_repo.find_by_email(user_email)
            if not user:
                return []
            
            return self.feedback_repo.find_by_user_id(user["_id"])
        except Exception as e:
            self.logger.error("Error in get_user_feedback service: %s", e)
            return []
    
    def get_feedback(self, feedback_id: str) -> Optional[Dict[str, Any]]:
        """Get feedback by ID."""
        try:
            return self.feedback_repo.find_by_id(feedback_id)
        except Exception as e:
            self.logger.error("Error in get_feedback service: %s", e)
            return None
