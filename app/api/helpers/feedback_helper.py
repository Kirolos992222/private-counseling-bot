"""Feedback service for LangSmith integration."""
import os
from typing import Optional
from langsmith import Client
from utils.logging_info import get_logger

logger = get_logger()


class FeedbackService:
    """Service to handle feedback submission to LangSmith."""
    
    def __init__(self):
        """Initialize LangSmith client."""
        self.client = None
        self._init_client()
    
    def _init_client(self):
        """Initialize LangSmith client with environment variables."""
        try:
            api_key = os.getenv("LANGCHAIN_API_KEY")
            if not api_key:
                raise ValueError("LANGCHAIN_API_KEY not found in environment")
            
            self.client = Client(api_key=api_key)
            logger.info("✅ LangSmith feedback client initialized")

        except Exception as e:
            logger.error(f"❌ Failed to initialize LangSmith client: {e}")
            raise e
    
    def create_feedback(
        self, 
        run_id: str, 
        score: int, 
        comment: Optional[str] = None
    ) -> dict:
        """
        Submit feedback to LangSmith for a specific run.
        
        Args:
            run_id: The LangSmith run ID to provide feedback for
            score: Star rating from 1-5
            comment: Optional text comment
            
        Returns:
            dict: Feedback submission result
            
        Raises:
            FeedbackError: If feedback submission fails
        """
        try:
            if not self.client:
                raise ValueError("LangSmith client not initialized")

            # Validate score
            if not isinstance(score, int) or score < 1 or score > 5:
                raise ValueError("Score must be an integer between 1 and 5")

            # Prepare feedback data
            feedback_data = {
                "score": score,
                "value": score / 5.0,  # Normalize to 0-1 for LangSmith
                "comment": comment or "",
                "feedback_source": "visa_bot_user_feedback"
            }
            
            # Submit feedback to LangSmith
            result = self.client.create_feedback(
                run_id=run_id,
                key="user_rating",
                score=feedback_data["value"],
                value=feedback_data["score"],
                comment=feedback_data["comment"],
                source_info={"source": feedback_data["feedback_source"]}
            )

            logger.info(f"✅ Feedback submitted for run {run_id}: {score}/5 stars")

            return {
                "success": True,
                "feedback_id": str(result.id),
                "run_id": run_id,
                "score": score,
                "comment": comment
            }
            
        except Exception as e:
            error_msg = f"Failed to submit feedback: {str(e)}"
            logger.error(f"❌ {error_msg}")
            raise ValueError(error_msg)

    def is_available(self) -> bool:
        """Check if feedback service is available."""
        return self.client is not None


# Global feedback service instance
feedback_service = FeedbackService()