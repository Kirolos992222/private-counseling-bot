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

        if not message_data.content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Message content required",
            )

        # If user message, get chat history BEFORE saving the current message
        if message_data.role == "user":
            conversation_hist = get_summarized_chat_history(conversation_id, current_user["email"])
            formatted_hist = "\n".join(
                [f"{msg['role']}: {msg['content']}" for msg in conversation_hist]
            )
            workflow_result = process_message_with_workflow(
                user_message=message_data.content,
                conversation_id=conversation_id,
                user_id=current_user["id"],
                conversation_history=conversation_hist
            )
            
            ai_response = workflow_result["response"]
            workflow_run_id = workflow_result.get("run_id")

        # Save user message AFTER getting the chat history
        result = api.send_message(
            conversation_id=conversation_id,
            user_email=current_user["email"],
            content=message_data.content,
            role=message_data.role,
            summary=formatted_hist
        )

        if message_data.role == "user":
            db._maybe_update_conversation_title(
                conversation_id=conversation_id,
                first_message=message_data.content,
                user_id=current_user["id"]
            )

        # If user message was sent successfully, save AI response with metadata
        if message_data.role == "user":

            ai_result = api.send_message(
                conversation_id=conversation_id,
                user_email=current_user["email"],
                content=ai_response,
                role="assistant",
                langsmith_run_id=workflow_run_id,
                workflow_metadata={"run_id": workflow_run_id},
            )

            background_tasks.add_task(
                update_message_summary_background,
                ai_result["message_id"],  
                ai_response 
            )

            return StandardResponse(
                success=True,
                message="Messages sent successfully",
                data={
                    "user_message": result,
                    "ai_message": ai_result,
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