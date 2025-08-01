from fastapi import APIRouter, HTTPException, status, Depends, BackgroundTasks
from app.db.database.manager import api, db
from ..helpers.auth_helpers import get_current_user
from ..helpers.chat_helpers import get_chat_history, process_message_with_workflow, get_summarized_chat_history, summarize_response
from app.api.schems.schema import StandardResponse, MessageCreate
from utils.logging_info import get_logger
from langsmith import tracing_context

logger = get_logger()

router = APIRouter()

with tracing_context(enabled=False):
    def update_message_summary_background(message_id: str, content: str):
        """Background task to generate and update message summary"""
        try:
            summary = summarize_response(content)
            # Update the message with the generated summary
            api.update_message_summary(message_id, summary)
        except Exception as e:
            logger.error(f"Error updating message summary: {e}")

@router.post("/conversations/{conversation_id}/messages", response_model=StandardResponse)
async def send_message(conversation_id: str, message_data: MessageCreate, background_tasks: BackgroundTasks):
    """Send a message to a conversation"""
    try:
        # Get user from email in the request data
        current_user = await get_current_user(message_data.email)
        logger.info(f"Current user: {current_user}")
        if not message_data.content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Message content required",
            )
        # If user message, get chat history BEFORE saving the current message
        if message_data.role == "user":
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
            logger.info("1")
            workflow_result = process_message_with_workflow(
                user_message=message_data.content,
                conversation_id=conversation_id,
                current_user=current_user,
                conversation_history=summarized_conversation_hist
            )
            logger.info("2")
            ai_response = workflow_result["response"]
            workflow_run_id = workflow_result.get("run_id")
        # Save user message AFTER getting the chat history
        result = db.send_message(
            conversation_id=conversation_id,
            user_id=current_user["_id"],
            role=message_data.role,
            summary=formatted_hist,
            content=message_data.content,
        )

        # Update conversation title if this is a user message
        if message_data.role == "user":
            db._maybe_update_conversation_title(
                conversation_id=conversation_id,
                first_message=message_data.content,
                user_id=current_user["_id"]
            )

        # If user message was sent successfully, save AI response with metadata
        if message_data.role == "user":
            # Generate summary of AI response immediately
            ai_response_summary = summarize_response(ai_response)
            
            ai_result = db.send_message(
                conversation_id=conversation_id,
                role="assistant",
                content=ai_response,
                user_id=current_user["_id"],
                langsmith_run_id=workflow_run_id,
                workflow_metadata={"run_id": workflow_run_id},
                summary=ai_response_summary  # Store the summary immediately
            )

            # Convert ObjectId to string for serialization
            user_message_data = result.copy()
            ai_message_data = ai_result.copy()
            
            if "message_id" in user_message_data:
                user_message_data["message_id"] = str(user_message_data["message_id"])
            if "message_id" in ai_message_data:
                ai_message_data["message_id"] = str(ai_message_data["message_id"])
            
            return StandardResponse(
                success=True,
                message="Messages sent successfully",
                data={
                    "user_message": user_message_data,
                    "ai_message": ai_message_data,
                    "ai_response": ai_response,
                    "workflow_metadata": {"run_id": workflow_run_id},
                },
            )

        return StandardResponse(
            success=True,
            message="Message sent successfully",
            data={"message_id": result},
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)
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