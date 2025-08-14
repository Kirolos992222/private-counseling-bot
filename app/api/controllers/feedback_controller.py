from fastapi import APIRouter, HTTPException, status
from app.api.services import FeedbackService
from app.api.schems.schema import StandardResponse
from utils.logging_info import get_logger
from typing import Dict, Any

logger = get_logger()
router = APIRouter()

# Initialize service
feedback_service = FeedbackService()


@router.post("/feedback", response_model=StandardResponse)
async def create_feedback(request: Dict[str, Any]):
    """Submit feedback for a conversation."""
    try:
        user_email = request.get("email")
        conversation_id = request.get("conversation_id")
        rating = request.get("rating")
        comment = request.get("comment")
        message_id = request.get("message_id")
        langsmith_run_id = request.get("langsmith_run_id")
        
        if not all([user_email, conversation_id, rating is not None]):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email, conversation_id, and rating are required"
            )
        
        if not isinstance(rating, int) or not (1 <= rating <= 5):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Rating must be an integer between 1 and 5"
            )
        
        result = feedback_service.create_feedback(
            user_email=user_email,
            conversation_id=conversation_id,
            rating=rating,
            comment=comment,
            message_id=message_id,
            langsmith_run_id=langsmith_run_id
        )
        
        if result["success"]:
            return StandardResponse(
                success=True,
                message=result["message"],
                data={"feedback_id": result["feedback_id"]}
            )
        else:
            status_code = status.HTTP_404_NOT_FOUND if "not found" in result["message"].lower() else status.HTTP_400_BAD_REQUEST
            raise HTTPException(
                status_code=status_code,
                detail=result["message"]
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error in create_feedback endpoint: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/conversations/{conversation_id}/feedback", response_model=StandardResponse)
async def get_conversation_feedback(conversation_id: str, email: str):
    """Get all feedback for a conversation."""
    try:
        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User email is required"
            )
        
        feedback_list = feedback_service.get_conversation_feedback(conversation_id, email)
        
        return StandardResponse(
            success=True,
            message="Feedback retrieved successfully",
            data={"feedback": feedback_list}
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error in get_conversation_feedback endpoint: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/users/{email}/feedback", response_model=StandardResponse)
async def get_user_feedback(email: str):
    """Get all feedback submitted by a user."""
    try:
        feedback_list = feedback_service.get_user_feedback(email)
        
        return StandardResponse(
            success=True,
            message="User feedback retrieved successfully",
            data={"feedback": feedback_list}
        )
    
    except Exception as e:
        logger.error("Error in get_user_feedback endpoint: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )
