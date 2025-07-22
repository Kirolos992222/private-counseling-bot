"""Feedback API routes."""
from fastapi import APIRouter, HTTPException, status, Depends
from typing import List, Optional
from app.db.database.manager import api, db
from app.core.src.langsmith_service import langsmith_service
from ..helpers.auth_helpers import get_current_user as auth_get_current_user
from app.api.schems.schema import StandardResponse, FeedbackCreate, FeedbackResponse

router = APIRouter()


@router.post("/feedback", response_model=StandardResponse)
async def create_feedback(
    feedback_data: FeedbackCreate,
    current_user: dict = Depends(auth_get_current_user)
):
    """Create feedback for a conversation or message."""
    print(f"🚀 FEEDBACK ROUTE CALLED with rating: {feedback_data.rating}")
    try:
        # Validate that the conversation belongs to the user
        conversation = db.get_conversation(feedback_data.conversation_id, current_user["id"])
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found or access denied"
            )
        
        # Store langsmith_run_id and langsmith_feedback_id if available
        langsmith_feedback_id = None
        langsmith_run_id = None
        
        # Get run ID from the message if message_id is provided
        if feedback_data.message_id:
            try:
                # Get the message to extract run_id
                messages = db.get_conversation_messages(feedback_data.conversation_id, current_user["email"])
                target_message = next((msg for msg in messages if msg["id"] == feedback_data.message_id), None)
                if target_message and target_message.get("langsmith_run_id"):
                    langsmith_run_id = target_message["langsmith_run_id"]
            except Exception as e:
                print(f"Error getting run ID from message: {e}")
        
        # Attempt to create feedback in LangSmith if available
        if langsmith_service.is_available():
            print("🔗 LangSmith service is available, attempting feedback creation...")
            try:
                # Always try to get the most recent LangSmith run ID since our workflow creates traces
                recent_runs = list(langsmith_service.client.list_runs(
                    project_name=langsmith_service.project_name, 
                    limit=5  # Get more recent runs to find a suitable one
                ))
                print(f"📊 Found {len(recent_runs)} recent runs")
                
                if recent_runs:
                    # Use the most recent successful run
                    for run in recent_runs:
                        print(f"🔍 Checking run {run.id} with status {run.status}")
                        if run.status == 'success':
                            actual_langsmith_run_id = str(run.id)
                            break
                    else:
                        # If no successful run found, use the most recent one
                        actual_langsmith_run_id = str(recent_runs[0].id)
                    
                    print(f"✅ Using LangSmith run ID: {actual_langsmith_run_id}")
                    
                    langsmith_feedback_id = langsmith_service.create_feedback(
                        run_id=actual_langsmith_run_id,
                        rating=feedback_data.rating,
                        comment=feedback_data.comment,
                        user_name=feedback_data.user_name,
                        metadata={
                            "conversation_id": feedback_data.conversation_id,
                            "message_id": feedback_data.message_id,
                            "user_id": current_user["id"],
                            "original_run_id": langsmith_run_id  # Keep our original run ID for reference
                        }
                    )
                    
                    # Convert UUID to string for MongoDB storage
                    if langsmith_feedback_id:
                        langsmith_feedback_id = str(langsmith_feedback_id)
                    
                    print(f"🎉 LangSmith feedback created successfully: {langsmith_feedback_id}")
                    
                    # Update the langsmith_run_id to the actual one used
                    langsmith_run_id = actual_langsmith_run_id
                else:
                    print("⚠️ No recent runs found in LangSmith")
                
            except Exception as e:
                # Log error but don't fail the request if LangSmith fails
                print(f"❌ LangSmith feedback creation failed: {e}")
                import traceback
                traceback.print_exc()
        
        # Use conversation_id as fallback for run_id if no specific message run_id
        if not langsmith_run_id:
            langsmith_run_id = f"conv_{feedback_data.conversation_id}"
        
        # Create feedback in local database
        feedback_id = db.create_feedback(
            user_id=current_user["id"],
            conversation_id=feedback_data.conversation_id,
            rating=feedback_data.rating,
            user_name=feedback_data.user_name,
            comment=feedback_data.comment,
            message_id=feedback_data.message_id,
            langsmith_feedback_id=langsmith_feedback_id,
            langsmith_run_id=langsmith_run_id
        )
        
        # Get the created feedback to return
        created_feedback = db.get_feedback(feedback_id, current_user["id"])
        
        return StandardResponse(
            success=True,
            message="Feedback created successfully",
            data={"feedback": created_feedback}
        )
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while creating feedback: {str(e)}"
        )


@router.get("/feedback/stats", response_model=StandardResponse)
async def get_feedback_stats(
    current_user: dict = Depends(auth_get_current_user)
):
    """Get feedback statistics for the current user."""
    try:
        user_feedback = db.get_user_feedback(current_user["id"], limit=1000)
        
        if not user_feedback:
            return StandardResponse(
                success=True,
                message="No feedback found",
                data={
                    "total_feedback": 0,
                    "average_rating": 0,
                    "rating_distribution": {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
                }
            )
        
        # Calculate statistics
        total_feedback = len(user_feedback)
        ratings = [f["rating"] for f in user_feedback]
        average_rating = sum(ratings) / len(ratings) if ratings else 0
        
        # Rating distribution
        rating_distribution = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
        for rating in ratings:
            rating_distribution[rating] += 1
        
        return StandardResponse(
            success=True,
            message="Feedback statistics retrieved successfully",
            data={
                "total_feedback": total_feedback,
                "average_rating": round(average_rating, 2),
                "rating_distribution": rating_distribution
            }
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while retrieving feedback statistics: {str(e)}"
        )


@router.get("/feedback/{feedback_id}", response_model=StandardResponse)
async def get_feedback(
    feedback_id: str,
    current_user: dict = Depends(auth_get_current_user)
):
    """Get feedback by ID."""
    try:
        feedback = db.get_feedback(feedback_id, current_user["id"])
        
        if not feedback:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Feedback not found or access denied"
            )
        
        return StandardResponse(
            success=True,
            message="Feedback retrieved successfully",
            data={"feedback": feedback}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while retrieving feedback: {str(e)}"
        )


@router.get("/conversations/{conversation_id}/feedback", response_model=StandardResponse)
async def get_conversation_feedback(
    conversation_id: str,
    current_user: dict = Depends(auth_get_current_user)
):
    """Get all feedback for a conversation."""
    try:
        feedback_list = db.get_conversation_feedback(conversation_id, current_user["id"])
        
        return StandardResponse(
            success=True,
            message="Conversation feedback retrieved successfully",
            data={"feedback": feedback_list}
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while retrieving conversation feedback: {str(e)}"
        )


@router.get("/users/me/feedback", response_model=StandardResponse)
async def get_user_feedback(
    current_user: dict = Depends(auth_get_current_user),
    limit: int = 50
):
    """Get all feedback by the current user."""
    try:
        feedback_list = db.get_user_feedback(current_user["id"], limit)
        
        return StandardResponse(
            success=True,
            message="User feedback retrieved successfully",
            data={"feedback": feedback_list}
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while retrieving user feedback: {str(e)}"
        )


