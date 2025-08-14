from typing import Optional, List, Dict, Any
from pydantic import EmailStr
# from app.db.database.manager import db, api
from app.db.database.database_facade import DatabaseFacade
from app.core.src.workflow import bot
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langsmith import tracing_context

db = DatabaseFacade()

llm = ChatOpenAI(
    model="gpt-4o",
    temperature=0.0,
)

def get_chat_history(conversation_id: str, user_email: EmailStr):
    """Get chat history for a user"""
    hist =  db.get_conversation_messages(conversation_id, user_email)

    history = []
    for msg in hist:
        history.append({"role": msg["role"], "content": msg["content"]})
    return history

def get_summarized_chat_history(conversation_id: str, user_email: EmailStr):
    """Get chat history with summaries for more efficient context usage"""
    hist = db.get_conversation_messages(conversation_id, user_email)

    history = []
    for msg in hist:
        history.append(
            {"role": msg["role"], "content": msg["content"], "summary": msg.get("summary", "")}
        )
    
    return history


async def stream_message_with_workflow(
    user_message: str,
    conversation_id: str,
    current_user,
    conversation_history: Optional[List[Dict[str, Any]]] = None,
):
    """
    Stream user message processing through the workflow.
    Yields each token as it's generated from whichever endpoint node executes.
    Returns the run_id and rewritten_query as the final yield.
    """
    conversation_history = conversation_history or []
    if isinstance(current_user, dict):
        user_id = current_user
        metadata = {"user_id": user_id}
    else:
        user_id = current_user['_id']
        metadata = {
            "user_id": current_user['_id'],
            "user_email": current_user['email'],
            "username": current_user['username'],
        }    
    
    run_id = None
    rewritten_query = None
    
    # Enhanced tracing context setup
    with tracing_context(
        metadata={
            **metadata,
            "conversation_id": conversation_id,
            "user_message": user_message[:100] + "..." if len(user_message) > 100 else user_message,
            "streaming": True
        },
        enabled=True,
        tags=["streaming", "workflow"]
    ):
        async for chunk in bot.stream_workflow(
            user_message=user_message,
            conversation_history=conversation_history,
            conversation_id=conversation_id,
            current_user=user_id,
            db_manager=db,
        ):
            # Check if this is the completion marker with run_id and rewritten_query
            if isinstance(chunk, dict) and chunk.get("__stream_complete__"):
                run_id = chunk.get("run_id")
                rewritten_query = chunk.get("rewritten_query")
                # Yield the run_id and rewritten_query as the final item
                yield {"__run_id__": run_id, "__rewritten_query__": rewritten_query}
            else:
                # Regular content chunk
                yield chunk

def summarize_response(response_content: str) -> str:
    """
    Summarize a response using the LLM.
    """
    llm = ChatOpenAI(model="gpt-3.5-turbo", temperature=0.1)
    
    messages = [
        SystemMessage(content="""You are a conversation summarizer. Your job is to create concise summaries of AI assistant responses for conversation history.

Focus on:
- Key program recommendations or information provided
- Important decisions or guidance given
- School names, program names, and specific details
- Requirements, costs, or application guidance mentioned

Keep the summary:
- Concise (2-3 sentences maximum)
- Factual and specific
- Preserving important names and details
- Written in past tense (e.g., "Recommended X programs", "Explained Y requirements")

Do NOT include:
- Greetings or pleasantries
- Generic advice
"""),
        HumanMessage(content=f"Please summarize the following AI response:\n\n{response_content}")
    ]
    
    try:
        response = llm.invoke(messages)
        return response.content
    except Exception as e:
        return response_content[:200] + "..." if len(response_content) > 200 else response_content
