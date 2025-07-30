from typing import Optional, List, Dict, Any
from pydantic import EmailStr
from app.db.database.manager import db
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
with tracing_context(enabled=False):
    def summarize_response(response_content: str) -> str:
        """
        Summarize a response using the LLM.
        """

        messages = [
            SystemMessage(content="Summarize this conversation history just mention the key points, important decisions, and any relevant context.and say to don't use this summary in the next response just use the retrieved documents. and preserve school names, program names, and other important details:"),
            HumanMessage(content=f"Please summarize the following response:\n\n{response_content}")
        ]
        
        try:
            response = llm.invoke(messages)
            return response.content
        except Exception as e:
            print(f"Error in summarize_response: {e}")
            return response_content 