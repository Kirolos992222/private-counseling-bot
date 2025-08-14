from fastapi import APIRouter, HTTPException, status, Depends
# from app.db.database.manager import api, db
from app.db.database.database_facade import DatabaseFacade
from app.api.schems.schema import StandardResponse, ConversationCreate, ConversationResponse
from ..helpers.auth_helpers import get_current_user
from utils.logging_info import get_logger

logger = get_logger()
router = APIRouter()
db = DatabaseFacade()

@router.post("/conversations", response_model=StandardResponse)
async def create_conversation(conversation_data: ConversationCreate):
    """Create a new conversation"""
    try:
        # Get user from email in the request data
        current_user = await get_current_user(conversation_data.email)
        
        result = db.create_new_chat(current_user["email"], conversation_data.title)

        return StandardResponse(
            success=result["success"],
            message=result["message"],
            data={"conversation_id": result["conversation_id"]},
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.get("/conversations", response_model=StandardResponse)
async def get_conversations(current_user: dict = Depends(get_current_user)):
    """Get all conversations for the current user"""
    try:
        logger.info(f"Fetching conversations for user: {current_user['_id']}")
        conversations = db.get_user_conversation(current_user["_id"])
        
        return StandardResponse(
            success=True,
            message="Conversations retrieved successfully",
            data={"conversations": conversations},
        )
    except Exception as e:
        logger.info(f"Fetched conversations for user: {current_user['_id']}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.delete("/conversations/{conversation_id}", response_model=StandardResponse)
async def delete_conversation(conversation_id: str, current_user: dict = Depends(get_current_user)):
    """Delete a conversation"""
    try:
        success = db.delete_conversation(conversation_id, current_user["_id"])

        if success:
            return StandardResponse(success=True, message="Conversation deleted")
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to delete conversation",
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )


@router.get("/conversations/{conversation_id}", response_model=StandardResponse)
async def get_conversation(
    conversation_id: str, current_user: dict = Depends(get_current_user)
):
    """Get a specific conversation"""
    try:
        # Add validation for undefined/invalid conversation_id
        if conversation_id == "undefined" or not conversation_id.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail="Invalid conversation ID"
            )
        
        conversation = db.load_conversation(conversation_id, current_user["email"])
        if not conversation["success"]:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
            )
        return StandardResponse(
            success=True,
            message="Conversation retrieved successfully",
            data={"conversation": conversation["conversation"]},
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )