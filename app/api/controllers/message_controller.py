from fastapi import APIRouter, HTTPException, status, Depends, Query
from fastapi.responses import StreamingResponse
from app.api.schemas.schema import StandardResponse, MessageCreate
from utils.logging_info import get_logger
from app.api.helpers.auth_helpers import get_current_user
from app.api.helpers.clerk_auth import get_current_user_email
from app.api.services.message_services import MessageService
from app.api.services.chat_service import ChatService

logger = get_logger()
router = APIRouter()

message_service = MessageService()


@router.get("/conversations/{conversation_id}/messages", response_model=StandardResponse)
async def get_conversation_messages(conversation_id: str, email: str = Query(..., description="User email address")):
    """Get all messages for a conversation."""
    try:
        # Get user info using email from query parameter
        current_user = await get_current_user(email)

        messages = message_service.get_conversation_messages(conversation_id)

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


@router.post("/conversations/{conversation_id}/messages/stream")
async def stream_message(conversation_id: str, message_data: MessageCreate):
    """Stream a message response from a conversation using the chat service."""
    print(f"🔄 Stream message endpoint called with conversation_id: {conversation_id}")
    print(f"📝 Message data: {message_data}")
    
    chat_service = ChatService(conversation_id)
    try:
        if not message_data.content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Message content required",
            )
        
        # Only support user messages for streaming
        if message_data.role != "user":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only user messages can be streamed",
            )
        
        # Stream response through chat service
        response_generator = chat_service.stream_chat(
            user_input=message_data.content,
            conversation_messages=chat_service.conversation_messages,
            excluded_ids=chat_service.excluded_ids
        )
        
        return StreamingResponse(
            response_generator,
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            }
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error in stream_message endpoint: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )