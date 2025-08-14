from fastapi import APIRouter, HTTPException, status, Depends
from fastapi.responses import StreamingResponse
# from app.db.database.manager import api, db
from app.db.database.database_facade import DatabaseFacade
from ..helpers.auth_helpers import get_current_user
from ..helpers.chat_helpers import get_chat_history, get_summarized_chat_history, summarize_response, stream_message_with_workflow
from app.core.src.workflow import bot
from app.api.schems.schema import StandardResponse, MessageCreate
from utils.logging_info import get_logger
from langsmith import tracing_context
import json

logger = get_logger()

router = APIRouter()

db = DatabaseFacade()

with tracing_context(enabled=False):
    def update_message_summary_background(message_id: str, content: str):
        """Background task to generate and update message summary"""
        try:
            summary = summarize_response(content)
            db.update_message_summary(message_id, summary)
        except Exception as e:
            pass  # Error updating message summary


@router.post("/conversations/{conversation_id}/messages/stream")
async def stream_message(conversation_id: str, message_data: MessageCreate):
    """Stream a message response from a conversation"""
    try:
        # Get user from email in the request data
        current_user = await get_current_user(message_data.email)
        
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
        
        # Get chat history BEFORE saving the current message
        conversation_hist = get_summarized_chat_history(conversation_id, current_user["email"])
        
        # Format history using summaries for assistant messages, full content for user messages
        formatted_messages = []
        for msg in conversation_hist:
            if msg['role'] == 'user':
                formatted_messages.append(f"User: {msg['content']}")
            elif msg['role'] == 'assistant':
                # Use summary if available, otherwise fall back to content
                text_to_use = msg.get('summary', '').strip() or msg['content']
                formatted_messages.append(f"Assistant: {text_to_use}")
                
        formatted_hist = "\n".join(formatted_messages)
        
        # Create conversation history with summaries for the workflow
        summarized_conversation_hist = []
        for msg in conversation_hist:
            msg_copy = msg.copy()
            if msg['role'] == 'assistant' and msg.get('summary'):
                # Replace content with summary for assistant messages
                msg_copy['content'] = msg['summary']
            summarized_conversation_hist.append(msg_copy)
        
        # Save user message FIRST
        user_result = db.send_message(
            conversation_id=conversation_id,
            user_id=current_user["_id"],
            role=message_data.role,
            summary=formatted_hist,
            content=message_data.content,
        )

        # Update conversation title if this is a user message
        db._maybe_update_conversation_title(
            conversation_id=conversation_id,
            first_message=message_data.content,
            user_id=current_user["_id"]
        )

        async def generate_response():
            """Generate streaming response"""
            full_response = ""
            workflow_run_id = None
            rewritten_query = None
            
            try:
                # Yield initial data with user message info
                user_msg_data = {"type": "user_message", "message_id": str(user_result['message_id'])}
                yield f"data: {json.dumps(user_msg_data)}\n\n"
                
                # Stream the AI response
                async for chunk in stream_message_with_workflow(
                    user_message=message_data.content,
                    conversation_id=conversation_id,
                    current_user=current_user,
                    conversation_history=summarized_conversation_hist
                ):
                    # Check if this is the run_id and rewritten_query marker
                    if isinstance(chunk, dict) and "__run_id__" in chunk:
                        workflow_run_id = chunk["__run_id__"]
                        rewritten_query = chunk.get("__rewritten_query__")
                    else:
                        # Regular content chunk
                        full_response += chunk
                        # Send each chunk to the client with properly formatted JSON
                        chunk_data = {"type": "content", "chunk": chunk}
                        yield f"data: {json.dumps(chunk_data)}\n\n"
                
                # Update user message with rewritten query if available
                if rewritten_query:
                    db.update_message_content(str(user_result['message_id']), rewritten_query)
                
                # Save the complete AI response
                ai_response_summary = summarize_response(full_response)
                
                ai_result = db.send_message(
                    conversation_id=conversation_id,
                    role="assistant",
                    content=full_response,
                    user_id=current_user["_id"],
                    langsmith_run_id=workflow_run_id,
                    workflow_metadata={"run_id": workflow_run_id},
                    summary=ai_response_summary
                )
                
                # Send completion data with the captured run_id
                complete_data = {"type": "complete", "ai_message_id": str(ai_result['message_id']), "run_id": workflow_run_id or ""}
                yield f"data: {json.dumps(complete_data)}\n\n"
                yield "data: [DONE]\n\n"
                
            except Exception as e:
                logger.error(f"Error in streaming response: {e}")
                error_data = {"type": "error", "message": f"Error generating response: {str(e)}"}
                yield f"data: {json.dumps(error_data)}\n\n"
                yield "data: [DONE]\n\n"
        
        return StreamingResponse(
            generate_response(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
                "Access-Control-Allow-Headers": "*",
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in stream_message: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail=str(e)
        )


@router.get("/conversations/{conversation_id}/messages", response_model=StandardResponse)
async def get_messages(
    conversation_id: str, current_user: dict = Depends(get_current_user)
):
    """Get all messages for a conversation"""
    try:
        messages = db.get_conversation_messages(conversation_id, current_user["email"])
        return StandardResponse(
            success=True,
            message="Messages retrieved successfully",
            data={"messages": messages},
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
        )
