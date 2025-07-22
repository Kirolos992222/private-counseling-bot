from typing import Optional, List, Dict, Any
from pydantic import EmailStr
from app.db.database.manager import db
from app.core.src.workflow import bot
import uuid
from langsmith import get_current_run_tree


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
    Process user message through the workflow and return the final response with metadata.
    This collects all chunks and returns the final AI response plus run information.
    """
    conversation_history = conversation_history or []
    
    # Generate a unique run ID for this conversation turn
    run_id = f"conv_{conversation_id}_{uuid.uuid4().hex[:8]}"
    langsmith_run_id = None  # Will be updated if LangSmith tracing is available

    final_response = ""
    workflow_metadata = {
        "run_id": run_id,
        "conversation_id": conversation_id,
        "user_id": user_id,
        "chunks_processed": []
    }
    
    try:        
        for chunk in bot.process_message_with_graph(
            user_message=user_message,
            conversation_history=conversation_history,
            conversation_id=conversation_id,
            user_id=user_id,
        ):
            if isinstance(chunk, dict):
                # Track which workflow nodes were executed
                workflow_metadata["chunks_processed"].extend(chunk.keys())
                
                # Extract LangSmith run ID from chunk if available
                for key in chunk:
                    if isinstance(chunk[key], dict) and "langsmith_run_id" in chunk[key]:
                        langsmith_run_id = chunk[key]["langsmith_run_id"]
                        print(f"🔗 Extracted LangSmith run ID from chunk: {langsmith_run_id}")
                
                if "general_question" in chunk:
                    final_response = chunk["general_question"]["response"]
                elif "sg_bot" in chunk:
                    final_response = chunk["sg_bot"]["response"]
    
        if not final_response:
            final_response = "I apologize, but I couldn't generate a response at this time."
        
        # Update metadata with LangSmith run ID if captured
        if langsmith_run_id:
            workflow_metadata["langsmith_run_id"] = langsmith_run_id
            print(f"✅ Updated metadata with LangSmith run ID: {langsmith_run_id}")
            
        return {
            "response": final_response,
            "metadata": workflow_metadata
        }
        
    except Exception as e:
        print(f"Error in workflow processing: {e}")
        return {
            "response": "I apologize, but I couldn't generate a response at this time.",
            "metadata": workflow_metadata
        }