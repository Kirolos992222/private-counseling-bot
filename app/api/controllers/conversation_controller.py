from fastapi import APIRouter, HTTPException, status, Depends
from app.api.helpers.auth_helpers import get_current_user
from app.api.helpers.clerk_auth import get_current_user_email
from app.api.schemas.schema import StandardResponse
from utils.logging_info import get_logger
from typing import Dict, Any
from app.db.database.database_facade import database_facade

logger = get_logger()
router = APIRouter()

@router.post("/conversations", response_model=StandardResponse)
async def create_conversation(
    request: Dict[str, Any],
    user_email: str = Depends(get_current_user_email)
):
    """Create a new conversation."""
    try:
        title = request.get("title", "New Chat")
        
        # Get user info using verified email from JWT
        current_user = await get_current_user(user_email)
        
        result = database_facade.create_conversation(current_user["_id"], title)
        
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
async def get_user_conversations(user_email: str = Depends(get_current_user_email)):
    """Get all conversations for a user."""
    try:
        # Get user info using verified email from JWT
        current_user = await get_current_user(user_email)
        
        conversations = database_facade.get_user_conversations(current_user["_id"]) #in facade
        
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
async def get_conversation(conversation_id: str, user_email: str = Depends(get_current_user_email)):
    """Get a specific conversation."""
    try:
        # Get user info using verified email from JWT
        current_user = await get_current_user(user_email)
        
        conversation = database_facade.get_user_conversation(conversation_id) #in facade
        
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
async def delete_conversation(conversation_id: str, user_email: str = Depends(get_current_user_email)):
    """Delete a conversation."""
    try:
        # Get user info using verified email from JWT
        current_user = await get_current_user(user_email)
        
        result = database_facade.delete_conversation(conversation_id)
        
        if result:
            return StandardResponse(
                success=True,
                message="Conversation deleted successfully"
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found or could not be deleted"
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
async def get_conversation_messages(conversation_id: str, user_email: str = Depends(get_current_user_email)):
    """Get all messages for a conversation."""
    try:
        # Get user info using verified email from JWT
        current_user = await get_current_user(user_email)

        messages = database_facade.get_conversation_messages(conversation_id)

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
