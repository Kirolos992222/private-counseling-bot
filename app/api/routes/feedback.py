"""Feedback routes for user ratings and comments."""
from fastapi import APIRouter, HTTPException
from app.api.schems.schema import FeedbackRequest, FeedbackResponse
from app.api.helpers.feedback_helper import feedback_service
from utils.logging_info import get_logger

logger = get_logger()
router = APIRouter(prefix="/feedback", tags=["feedback"])

@router.post("/", response_model=FeedbackResponse)
async def submit_feedback(feedback: FeedbackRequest):
    """
    Submit user feedback for a chat message.

    run_id: LangSmith run ID for the message (required for LangSmith integration)
    score: Rating from 1-5 stars
    comment: Optional text comment
    message_id: Alternative identifier if run_id not available
    """
    try:
        # Add debug logging
        logger.info(f"📝 Feedback received - run_id: '{feedback.run_id}', score: {feedback.score}, message_id: '{feedback.message_id}'")
        
        # Check if feedback service is available
        if not feedback_service.is_available():
            logger.warning("❌ Feedback service not available")
            raise HTTPException(
                status_code=503,
                detail="Feedback service unavailable")
        
        # Validate score range
        if feedback.score < 1 or feedback.score > 5:
            raise HTTPException(
                status_code=422,
                detail="Score must be between 1 and 5")
        
        # Check if we have a run_id for LangSmith integration
        if not feedback.run_id or feedback.run_id in ['None', 'null', 'undefined', '']:
            logger.warning(f"⚠️ No valid run_id for LangSmith: '{feedback.run_id}'")
            # If no run_id, we can still accept feedback but won't submit to LangSmith
            return FeedbackResponse(
                success=True,
                message=f"Thank you for your {feedback.score}-star rating! (Note: This feedback could not be submitted to LangSmith due to missing run ID)",
                run_id=feedback.run_id or "N/A")
        
        logger.info(f"🚀 Attempting to submit feedback to LangSmith with run_id: '{feedback.run_id}'")
        
        # Submit feedback to LangSmith
        result = feedback_service.create_feedback(
            run_id=feedback.run_id,
            score=feedback.score,
            comment=feedback.comment)
        
        return FeedbackResponse(
            success=True,
            message=f"Thank you for your {feedback.score}-star rating!",
            run_id=feedback.run_id)
        
    except ValueError as e:
        # This is raised by the feedback service
        raise HTTPException(
            status_code=400,
            detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to submit feedback: {str(e)}")