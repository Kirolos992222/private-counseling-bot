from fastapi import APIRouter, HTTPException, status, Query
from app.api.helpers.auth_helpers import get_current_user
from app.api.schemas.schema import StandardResponse, ConversationCreate  # Add ConversationCreate import
from utils.logging_info import get_logger
from app.api.services.conversation_services import ConversationService
from app.api.services.user_services import UserService

logger = get_logger()
router = APIRouter()

conversation_service = ConversationService()
user_service = UserService()

@router.post("/conversations", response_model=StandardResponse)
async def create_conversation(
    title: str = Query("new chat", description="Title of the conversation"),
    user_id: str = Query(..., description="Your User ID"),  # Make user_id optional with default
):
    """Create a new conversation."""

    result = conversation_service.create_conversation(user_id, title)
    if result["success"]:
        return StandardResponse(
            success=True,
            message=result["message"],
            data={"conversation_id": result["conversation_id"]},
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=result["message"]
        )

@router.get("/conversations", response_model=StandardResponse)
async def get_user_conversations(
    user_id: str = Query(..., description="Your User ID")
):
    """Get all conversations for a user."""
    conversations = conversation_service.get_user_conversations(
        user_id
    ) 

    return StandardResponse(
        success=True,
        message="Conversations retrieved successfully",
        data={"conversations": conversations},
    )

@router.get("/conversations/{conversation_id}", response_model=StandardResponse)
async def get_conversation(conversation_id: str):
    """Get a specific conversation."""

    conversation = conversation_service.get_conversation(
        conversation_id
    )  # in facade

    if conversation:
        return StandardResponse(
            success=True,
            message="Conversation retrieved successfully",
            data={"conversation": conversation},
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found or access denied",
        )
    
@router.delete("/conversations/{conversation_id}", response_model=StandardResponse)
async def delete_conversation(conversation_id: str):
    """Delete a conversation."""
    result = conversation_service.delete_conversation(conversation_id)

    if result["success"]:
        return StandardResponse(success=True, message=result["message"])
    else:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=result["message"]
        )
