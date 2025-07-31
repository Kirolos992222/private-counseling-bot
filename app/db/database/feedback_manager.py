from typing import List, Optional
from datetime import datetime
from bson import ObjectId
from app.db.schemas.feedback import FeedbackSchema
from utils.logging_info import get_logger

logger = get_logger()

class FeedbackManager:
    def __init__(self, feedback_collection, conversation_getter):
        self.feedback = feedback_collection
        self.get_conversation = conversation_getter

    def create_feedback(self, user_id: str, conversation_id: str, rating: int, user_name: str, comment: Optional[str] = None, message_id: Optional[str] = None, langsmith_feedback_id: Optional[str] = None, langsmith_run_id: Optional[str] = None) -> str:
        try:
            conversation = self.get_conversation(conversation_id, user_id)
            if not conversation:
                raise ValueError("Conversation not found or access denied")
            if not (1 <= rating <= 5):
                raise ValueError("Rating must be between 1 and 5")
            feedback_doc = FeedbackSchema.create_document(
                user_id=user_id,
                conversation_id=conversation_id,
                rating=rating,
                user_name=user_name,
                comment=comment,
                message_id=message_id,
                langsmith_feedback_id=langsmith_feedback_id,
                langsmith_run_id=langsmith_run_id
            )
            result = self.feedback.insert_one(feedback_doc)
            return str(result.inserted_id)
        except Exception as e:
            logger.error(f"Error creating feedback: {e}")
            raise e

    def get_feedback(self, feedback_id: str, user_id: str) -> Optional[dict]:
        try:
            feedback_doc = self.feedback.find_one({
                "_id": ObjectId(feedback_id),
                "user_id": user_id
            })
            if feedback_doc:
                return FeedbackSchema.to_response_format(feedback_doc)
            return None
        except Exception as e:
            logger.error(f"Error getting feedback: {e}")
            return None

    def get_conversation_feedback(self, conversation_id: str, user_id: str) -> List[dict]:
        try:
            conversation = self.get_conversation(conversation_id, user_id)
            if not conversation:
                return []
            feedback_docs = list(self.feedback.find({
                "conversation_id": conversation_id
            }).sort("created_at", -1))
            return [FeedbackSchema.to_response_format(doc) for doc in feedback_docs]
        except Exception as e:
            logger.error(f"Error getting conversation feedback: {e}")
            return []

    def get_user_feedback(self, user_id: str, limit: int = 50) -> List[dict]:
        try:
            feedback_docs = list(self.feedback.find({
                "user_id": user_id
            }).sort("created_at", -1).limit(limit))
            return [FeedbackSchema.to_response_format(doc) for doc in feedback_docs]
        except Exception as e:
            logger.error(f"Error getting user feedback: {e}")
            return []

    def update_feedback_langsmith_id(self, feedback_id: str, user_id: str, langsmith_feedback_id: str) -> bool:
        try:
            result = self.feedback.update_one(
                {"_id": ObjectId(feedback_id), "user_id": user_id},
                {
                    "$set": {
                        "langsmith_feedback_id": langsmith_feedback_id,
                        "updated_at": datetime.utcnow()
                    }
                }
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Error updating feedback LangSmith ID: {e}")
            return False
