"""Feedback routes for user ratings and comments."""
from fastapi import APIRouter, HTTPException
from app.api.schems.schema import FeedbackRequest, FeedbackResponse
from app.api.helpers.feedback_helper import feedback_service

router = APIRouter(prefix="/feedback", tags=["feedback"])

@router.post("/", response_model=FeedbackResponse)
async def submit_feedback(feedback: FeedbackRequest):
    """
    Submit user feedback for a chat message.

    run_id: LangSmith run ID for the message
    score: Rating from 1-5 stars
    comment: Optional text comment
    """
    try:
        # Check if feedback service is available
        if not feedback_service.is_available():
            raise HTTPException(
                status_code=503,
                detail="Feedback service unavailable")
    # Validate score range
        if feedback.score < 1 or feedback.score > 5:
            raise HTTPException(
                status_code=422,
                detail="Score must be between 1 and 5")
    # Submit feedback to LangSmith
        result = feedback_service.create_feedback(
        run_id=feedback.run_id,
        score=feedback.score,
        comment=feedback.comment)
        return FeedbackResponse(
            success=True,
            message=f"Thank you for your {feedback.score}-star rating!",
            run_id=feedback.run_id)
    except FeedbackError as e:
        raise e
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to submit feedback: {str(e)}")