from app.api.services.message_services import MessageService
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from app.core.src.prompts import pull_prompt_from_langsmith
from langsmith.run_helpers import tracing_context

message_service = MessageService()


def get_summarized_chat_history(conversation_id: str):
    """Get chat history with summaries for more efficient context usage"""

    hist = message_service.get_conversation_messages(conversation_id)

    history = []
    for msg in hist:
        history.append(
            {
                "role": msg["role"],
                "content": msg["content"],
                "summary": msg.get("summary", ""),
                "rewritten_query": msg.get("rewritten_query", ""),
            }
        )
    return history


def summarize_response(response_content: str) -> str:
    """
    Summarize a response using the LLM.
    """
    with tracing_context(enabled=False):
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
