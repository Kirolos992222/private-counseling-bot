from typing import Optional, List, Dict, Any
from pydantic import EmailStr
from app.db.database.manager import db
from app.core.src.workflow import bot


def get_chat_history(conversation_id: str, user_email: EmailStr):
    """Get chat history for a user"""
    hist = db.get_conversation_messages(conversation_id, user_email)

    history = []
    for msg in hist:
        history.append({"role": msg["role"], "content": msg["content"]})
    return history


def process_message_with_workflow(
    user_message: str,
    conversation_id: str,
    user_id: str,
    conversation_history: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Process user message through the workflow and return the final response.
    This collects all chunks and returns the final AI response.
    """
    conversation_history = conversation_history or []

    final_response = ""
    for chunk in bot.process_message_with_graph(
        user_message=user_message,
        conversation_history=conversation_history,
        conversation_id=conversation_id,
        user_id=user_id,
    ):
        if isinstance(chunk, dict):
            if "general_question" in chunk:
                final_response = chunk["general_question"]["response"]
            elif "sg_bot" in chunk:
                final_response = chunk["sg_bot"]["response"]
    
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

