from fastapi import APIRouter, HTTPException, status, Depends
from app.api.services import ConversationService, MessageService
from app.api.helpers.auth_helpers import get_current_user
from app.api.schems.schema import StandardResponse
from utils.logging_info import get_logger
from typing import Dict, Any

logger = get_logger()
router = APIRouter()

# Initialize services
conversation_service = ConversationService()
message_service = MessageService()


@router.post("/conversations", response_model=StandardResponse)
async def create_conversation(request: Dict[str, Any]):
    """Create a new conversation."""
    try:
        user_email = request.get("email")
        title = request.get("title", "New Chat")
        
        if not user_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User email is required"
            )
        
        # Get user info
        current_user = await get_current_user(user_email)
        
        result = conversation_service.create_conversation(current_user["_id"], title)
        
        if result["success"]:
            return StandardResponse(
                success=True,
                message=result["message"],
                data={"conversation_id": result["conversation_id"]}
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=result["message"]
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error in create_conversation endpoint: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/conversations", response_model=StandardResponse)
async def get_user_conversations(email: str):
    """Get all conversations for a user."""
    try:
        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User email is required"
            )
        
        # Get user info
        current_user = await get_current_user(email)
        
        conversations = conversation_service.get_user_conversations(current_user["_id"])
        
        return StandardResponse(
            success=True,
            message="Conversations retrieved successfully",
            data={"conversations": conversations}
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error in get_user_conversations endpoint: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/conversations/{conversation_id}", response_model=StandardResponse)
async def get_conversation(conversation_id: str, email: str):
    """Get a specific conversation."""
    try:
        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User email is required"
            )
        
        # Get user info
        current_user = await get_current_user(email)
        
        conversation = conversation_service.get_conversation(conversation_id, current_user["_id"])
        
        if conversation:
            return StandardResponse(
                success=True,
                message="Conversation retrieved successfully",
                data={"conversation": conversation}
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found or access denied"
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error in get_conversation endpoint: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.delete("/conversations/{conversation_id}", response_model=StandardResponse)
async def delete_conversation(conversation_id: str, request: Dict[str, Any]):
    """Delete a conversation."""
    try:
        user_email = request.get("email")
        
        if not user_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User email is required"
            )
        
        # Get user info
        current_user = await get_current_user(user_email)
        
        result = conversation_service.delete_conversation(conversation_id, current_user["_id"])
        
        if result["success"]:
            return StandardResponse(
                success=True,
                message=result["message"]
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
        logger.error("Error in delete_conversation endpoint: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@router.get("/conversations/{conversation_id}/messages", response_model=StandardResponse)
async def get_conversation_messages(conversation_id: str, email: str):
    """Get all messages for a conversation."""
    try:
        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User email is required"
            )
        
        # Get user info
        current_user = await get_current_user(email)
        
        messages = message_service.get_conversation_messages(conversation_id, current_user["_id"])
        
        return StandardResponse(
            success=True,
            message="Messages retrieved successfully",
            data={"messages": messages}
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error in get_conversation_messages endpoint: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )
