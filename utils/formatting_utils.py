from langchain_core.messages import HumanMessage, AIMessage

def convert_db_messages_to_langchain(messages):
    history = []    
    for message in messages:
        if isinstance(message, dict):
            if message['role'] == "user":
                history.append(HumanMessage(content=message['content']))
            elif message['role'] == "assistant":
                history.append(AIMessage(content=message['summary']))
        else:
            history.append(message)  
    return history

def summarize_response(response_content: str) -> str:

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

streaming_helper = StreamingHelper()
