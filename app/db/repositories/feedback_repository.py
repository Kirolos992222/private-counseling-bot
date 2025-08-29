from typing import List, Optional, Dict, Any
from app.db.database.managers.base_manager import BaseManager
from .interfaces.base_repo import IBaseRepository
from bson import ObjectId


class FeedbackRepository(BaseManager, IBaseRepository):
    """MongoDB implementation of feedback repository."""
    
    def __init__(self, db=None):
        super().__init__(db)
        self.feedback = self.db["feedback"]

    # Base Repository Methods
    def find_by_id(self, entity_id: str, user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Find feedback by ID, optionally filtered by user_id."""
        
        try:
            query = {"_id": ObjectId(entity_id)}
            if user_id:
                query["user_id"] = ObjectId(user_id)
                
            feedback = self.feedback.find_one(query)
            if feedback:
                feedback["_id"] = str(feedback["_id"])
                feedback["user_id"] = str(feedback["user_id"])
                feedback["conversation_id"] = str(feedback["conversation_id"])
                if feedback.get("message_id"):
                    feedback["message_id"] = str(feedback["message_id"])
            return feedback
        except Exception as e:
            self.logger.error(f"Error finding feedback by ID {entity_id}: {e}")
            return None
    
    def create(
            self,
            user_id: str,
            conversation_id: str,
            rating: int,
            user_name: str,
            comment: Optional[str] = None,
            message_id: Optional[str] = None,
            langsmith_feedback_id: Optional[str] = None,
            langsmith_run_id: Optional[str] = None
            ) -> str:
        """Create new feedback with full context."""
        from datetime import datetime
        try:
            feedback_data = {
                "user_id": ObjectId(user_id),
                "conversation_id": ObjectId(conversation_id),
                "rating": rating,
                "user_name": user_name,
                "comment": comment,
                "timestamp": datetime.utcnow(),
                "langsmith_feedback_id": langsmith_feedback_id,
                "langsmith_run_id": langsmith_run_id
            }
            
            if message_id:
                feedback_data["message_id"] = ObjectId(message_id)
            
            result = self.feedback.insert_one(feedback_data)
            return str(result.inserted_id)
        except Exception as e:
            self.logger.error(f"Error creating feedback: {e}")
            return None
    
    # def create(self, data: Dict[str, Any]) -> str:
    #     """Create new feedback and return ID."""
    #     try:
    #         # Convert ObjectId strings
    #         if "user_id" in data and isinstance(data["user_id"], str):
    #             data["user_id"] = ObjectId(data["user_id"])
    #         if "conversation_id" in data and isinstance(data["conversation_id"], str):
    #             data["conversation_id"] = ObjectId(data["conversation_id"])
    #         if "message_id" in data and isinstance(data["message_id"], str):
    #             data["message_id"] = ObjectId(data["message_id"])
            
    #         result = self.feedback.insert_one(data)
    #         return str(result.inserted_id)
    #     except Exception as e:
    #         self.logger.error(f"Error creating feedback: {e}")
    #         return None
    
    def update(self, entity_id: str, data: Dict[str, Any], user_id: Optional[str] = None) -> bool:
        """Update feedback by ID, optionally filtered by user_id."""
        try:
            query = {"_id": ObjectId(entity_id)}
            if user_id:
                query["user_id"] = ObjectId(user_id)
                
            result = self.feedback.update_one(query, {"$set": data})
            return result.modified_count > 0
        except Exception as e:
            self.logger.error(f"Error updating feedback {entity_id}: {e}")
            return False
    
    def delete(self, entity_id: str) -> bool:
        """Delete feedback by ID."""
        try:
            result = self.feedback.delete_one({"_id": ObjectId(entity_id)})
            return result.deleted_count > 0
        except Exception as e:
            self.logger.error(f"Error deleting feedback {entity_id}: {e}")
            return False
    
    # # Feedback-specific Methods
    # def find_by_conversation_id(self, conversation_id: str) -> List[Dict[str, Any]]:
    #     """Get all feedback for a conversation."""
    #     try:
    #         feedbacks = list(self.feedback.find(
    #             {"conversation_id": ObjectId(conversation_id)}
    #         ).sort("timestamp", -1))
            
    #         for fb in feedbacks:
    #             fb["_id"] = str(fb["_id"])
    #             fb["user_id"] = str(fb["user_id"])
    #             fb["conversation_id"] = str(fb["conversation_id"])
    #             if fb.get("message_id"):
    #                 fb["message_id"] = str(fb["message_id"])
            
    #         return feedbacks
    #     except Exception as e:
    #         self.logger.error(f"Error finding feedback for conversation {conversation_id}: {e}")
    #         return []
    
    # def find_by_user_id(self, user_id: str) -> List[Dict[str, Any]]:
    #     """Get all feedback by user."""
    #     try:
    #         feedbacks = list(self.feedback.find(
    #             {"user_id": ObjectId(user_id)}
    #         ).sort("timestamp", -1))
            
    #         for fb in feedbacks:
    #             fb["_id"] = str(fb["_id"])
    #             fb["user_id"] = str(fb["user_id"])
    #             fb["conversation_id"] = str(fb["conversation_id"])
    #             if fb.get("message_id"):
    #                 fb["message_id"] = str(fb["message_id"])
            
    #         return feedbacks
    #     except Exception as e:
    #         self.logger.error(f"Error finding feedback for user {user_id}: {e}")
    #         return []
    def find_all(self):
        pass