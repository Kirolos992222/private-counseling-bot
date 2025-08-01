from typing import Optional, List, Dict, Any
from pydantic import EmailStr
from app.db.database.manager import db, api
from app.core.src.workflow import bot
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_openai import ChatOpenAI
from langsmith import tracing_context


llm = ChatOpenAI(
    model="gpt-4o",
    temperature=0.0,
)

def get_chat_history(conversation_id: str, user_email: EmailStr):
    """Get chat history for a user"""
    hist = db.get_conversation_messages(conversation_id, user_email)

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


def process_message_with_workflow(
    user_message: str,
    conversation_id: str,
    current_user,
    conversation_history: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Process user message through the workflow and return the final response.
    This collects all chunks and returns the final AI response.
    """
    conversation_history = conversation_history or []
    print(f"type of current user {type(current_user)}")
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
    
    with tracing_context(
        metadata=metadata,
        enabled=True
    ):
        print(f"debug user id: {current_user}")
        print(type(user_id))
        final_response = ""
        for chunk in bot.process_message_with_graph(
            user_message=user_message,
            conversation_history=conversation_history,
            conversation_id=conversation_id,
            current_user=user_id,
            db_manager=db,
        ):
            if isinstance(chunk, dict):
                if "general_question" in chunk:
                    final_response = chunk["general_question"]["response"]
                elif "sg_bot" in chunk:
                    final_response = chunk["sg_bot"]["response"]
                elif "rules" in chunk:
                    final_response = chunk["rules"]["response"]
    
    run_id = bot.get_last_run_id()
    if run_id:
        return {
            "response": final_response or "I apologize, but I couldn't generate a response at this time.",
            "run_id": run_id,
        }
    
    return {
        "response": final_response or "I apologize, but I couldn't generate a response at this time.",
        "run_id": None,
    }

def summarize_response(response_content: str) -> str:
    """
    Summarize a response using the LLM.
    """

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
        print(f"Error in summarize_response: {e}")
        return response_content