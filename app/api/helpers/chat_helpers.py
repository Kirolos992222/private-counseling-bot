from typing import Optional, List, Dict, Any

# from pydantic import EmailStr
# from app.db.database.manager import db, api
# from app.db.database.database_facade import DatabaseFacade
from app.api.services.message_services import MessageService
from app.core.src.workflow import bot
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langsmith import tracing_context
from app.core.src.prompts import pull_prompt_from_langsmith

message_service = MessageService()

llm = ChatOpenAI(
    model="gpt-4o",
    temperature=0.0,
)


def get_chat_history(conversation_id: str):
    """Get chat history for a user"""
    hist = message_service.get_conversation_messages(conversation_id)

    history = []
    for msg in hist:
        history.append({"role": msg["role"], "content": msg["content"]})
    return history


def get_summarized_chat_history(conversation_id: str):
    """Get chat history with summaries for more efficient context usage"""
    print(f"🔍 Getting conversation history for: {conversation_id}")

    try:
        hist = message_service.get_conversation_messages(conversation_id)
        print(f"📝 Raw messages from DB: {len(hist)}")

        if hist:
            print(f"📋 Sample message: {hist[0] if hist else 'None'}")

    except Exception as e:
        print(f"❌ Error retrieving messages: {e}")
        hist = []

    history = []
    for i, msg in enumerate(hist):
        print(
            f"📄 Processing message {i}: role={msg.get('role')}, content_length={len(msg.get('content', ''))}"
        )
        history.append(
            {
                "role": msg["role"],
                "content": msg["content"],
                "summary": msg.get("summary", ""),
                "rewritten_query": msg.get("rewritten_query", ""),
            }
        )

    print(f"✅ Returning {len(history)} formatted messages")
    return history


# async def stream_message_with_workflow(
#     user_message: str,
#     conversation_id: str,
#     current_user,
#     conversation_history: Optional[List[Dict[str, Any]]] = None,
# ):
#     """
#     Stream user message processing through the workflow.
#     Yields each token as it's generated from whichever endpoint node executes.
#     Returns the run_id and rewritten_query as the final yield.
#     """
#     conversation_history = conversation_history or []
#     if isinstance(current_user, dict):
#         user_id = current_user
#         metadata = {"user_id": user_id}
#     else:
#         user_id = current_user['_id']
#         metadata = {
#             "user_id": current_user['_id'],
#             "user_email": current_user['email'],
#             "username": current_user['username'],
#         }

#     run_id = None
#     rewritten_query = None

#     # Enhanced tracing context setup
#     with tracing_context(
#         metadata={
#             **metadata,
#             "conversation_id": conversation_id,
#             "user_message": user_message[:100] + "..." if len(user_message) > 100 else user_message,
#             "streaming": True
#         },
#         enabled=True,
#         tags=["streaming", "workflow"]
#     ):
#         async for chunk in bot.stream_workflow(

#         ):
#             # Check if this is the completion marker with run_id and rewritten_query
#             if isinstance(chunk, dict) and chunk.get("__stream_complete__"):
#                 run_id = chunk.get("run_id")
#                 rewritten_query = chunk.get("rewritten_query")
#                 # Yield the run_id and rewritten_query as the final item
#                 yield {"__run_id__": run_id, "__rewritten_query__": rewritten_query}
#             else:
#                 # Regular content chunk
#                 yield chunk


def summarize_response(response_content: str) -> str:
    """
    Summarize a response using the LLM.
    """
    llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0.1)

    prompt = pull_prompt_from_langsmith("ai-summarize-prompt")
    combined_prompt = prompt.format(ai_response=response_content)
    messages = [HumanMessage(content=combined_prompt)]

    try:
        response = llm.invoke(messages)
        return response.content
    except Exception as e:
        print(f"Error in summarize_response: {e}")
        return (
            response_content[:200] + "..."
            if len(response_content) > 200
            else response_content
        )
