"""
Centralized formatting utilities for the counselling bot.
Handles all chat history formatting and content processing.
"""
from langchain_core.messages import HumanMessage, AIMessage


class ChatFormatter:
    """Centralized chat formatting utilities."""
    
    def format_content(self, content):
        """
        Format the content for better readability.
        """
        if isinstance(content, list):
            return "\n".join([f"{item}" for item in content])
        elif isinstance(content, str):
            return content
        else:
            return str(content)

    def format_history_with_summary(self, history):
        """
        Format the conversation history including user inputs and summarized AI responses.
        """
        formatted_messages = []

        for msg in history:
            if isinstance(msg, HumanMessage):
                formatted_messages.append(
                    f"Human: {msg.rewritten_query if hasattr(msg, 'rewritten_query') else msg.content}"
                )
            elif isinstance(msg, dict) and "role" in msg:
                # Handle dictionary format with role key
                if msg.get("role") == "user":
                    formatted_messages.append(f"Human: {msg.get('rewritten_query', '')}")
                elif msg.get("role") == "assistant":
                    # Use summary if available, otherwise use content
                    summary = msg.get("summary", "")
                    content = msg.get("content", "")
                    text_to_use = summary if summary.strip() else content
                    formatted_messages.append(f"AI: {text_to_use}")
                    formatted_messages.append(f"\n {'='*100} \n")
            else:
                # For AI messages, use summary if available, otherwise use content
                summary = getattr(msg, "summary", "") if hasattr(msg, "summary") else ""
                content = msg.content if hasattr(msg, "content") else str(msg)
                text_to_use = summary if summary.strip() else content
                formatted_messages.append(f"AI: {text_to_use}")
                formatted_messages.append(f"\n {'='*100} \n")
        return "\n".join(formatted_messages)

    def get_summarized_chat_history(self, conversation_id: str):
        """Get chat history with summaries for more efficient context usage"""
        #i imported here to avoid circular dependencies (for some reason it was happening)
        from app.api.services.message_services import MessageService
        
        message_service = MessageService()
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

    def convert_db_messages_to_langchain(self, db_messages):
        """Convert database message format to LangChain messages"""
        if not db_messages:
            return []
        
        langchain_messages = []
        for msg in db_messages:
            if isinstance(msg, dict) and "role" in msg:
                if msg.get("role") == "user":
                    # Use rewritten_query if available, otherwise content
                    content = msg.get("rewritten_query") or msg.get("content", "")
                    if content.strip():
                        langchain_messages.append(HumanMessage(content=content))
                elif msg.get("role") == "assistant":
                    content = msg.get("content", "")
                    if content.strip():
                        langchain_messages.append(AIMessage(content=content))
            else:
                # Already LangChain message, keep as is
                langchain_messages.append(msg)
        
        return langchain_messages

    def summarize_response(self, response_content: str) -> str:
        """
        Summarize a response using the LLM.
        """
        # Import here to avoid dependency issues
        try:
            from langchain_openai import ChatOpenAI
            from app.core.src.prompts import pull_prompt_from_langsmith
            from langsmith.run_helpers import tracing_context
            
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
        except ImportError as e:
            print(f"Import error in summarize_response: {e}")
            return (
                response_content[:200] + "..."
                if len(response_content) > 200
                else response_content
            )


class StreamingHelper:
    """Unified streaming pattern for agents."""
    
    @staticmethod
    async def stream_llm_response(llm, messages):
        """
        Unified streaming pattern for LLM responses.
        Returns the full accumulated response.
        """
        full_response = ""
        
        async for chunk in llm.astream(messages):
            if hasattr(chunk, "content") and chunk.content:
                full_response += chunk.content
        
        return full_response.strip()


#future addition, move all imports at the beginning of the file and check if everything works.

#global instances for easy import
chat_formatter = ChatFormatter()
streaming_helper = StreamingHelper()