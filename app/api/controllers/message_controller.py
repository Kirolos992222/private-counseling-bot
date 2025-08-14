from fastapi import APIRouter, HTTPException, status
from fastapi.responses import StreamingResponse
from app.api.services import ChatService
from app.api.schems.schema import MessageCreate
from utils.logging_info import get_logger

logger = get_logger()
router = APIRouter()

# Initialize service
chat_service = ChatService()


@router.post("/conversations/{conversation_id}/messages/stream")
async def stream_message(conversation_id: str, message_data: MessageCreate):
    """Stream a message response from a conversation using the chat service."""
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
        response_generator = chat_service.stream_chat_response(
            conversation_id=conversation_id,
            user_email=message_data.email,
            message_content=message_data.content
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
