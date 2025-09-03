"""
Feedback service for handling user feedback.
"""

from app.db.database.managers.conversation_manager import ConversationManager
from app.db.database.managers.feedback_manager import FeedbackManager
from app.db.repositories.feedback_repository import FeedbackRepository
from typing import List, Optional, Dict, Any


class FeedbackService:
    def __init__(self):
        self.feedback_repo = FeedbackRepository()
        self.conversation_manager = ConversationManager()
        self.feedback_manager = FeedbackManager(
            self.feedback_repo, self.conversation_manager.get_conversation
        )

    def create_feedback(
        self,
        conversation_id: str,
        rating: int,
        user_name: str,
        comment: Optional[str] = None,
        message_id: Optional[str] = None,
        langsmith_feedback_id: Optional[str] = None,
        langsmith_run_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create new feedback."""
        return self.feedback_repo.create(
            conversation_id,
            rating,
            user_name,
            comment,
            message_id,
            langsmith_feedback_id,
            langsmith_run_id,
        )

    def get_conversation_feedback(
        self, conversation_id: str, feedback_repo: FeedbackRepository
    ) -> List[dict]:
        return self.feedback_manager.get_conversation_feedback(
            conversation_id, feedback_repo
        )

    def get_user_feedback(
        self, user_id: str, feedback_repo: FeedbackRepository, limit=50
    ) -> List[dict]:
        return self.feedback_manager.get_user_feedback(user_id, feedback_repo, limit)

    def update_feedback_langsmith_id(
        self,
        feedback_id: str,
        user_id: str,
        langsmith_feedback_id: str,
        feedback_repo: FeedbackRepository,
    ) -> bool:
        return self.feedback_manager.update_feedback_langsmith_id(
            feedback_id, user_id, langsmith_feedback_id, feedback_repo
        )
