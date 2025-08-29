from langchain_google_genai import ChatGoogleGenerativeAI
# database import 
# import the function that pull the prompt from langsmith "title-update-prompt"
#TODO: using it in the new api structure



def update_conversation_title_optimized(conversation_id, user_email):
    """Optimized version for API use"""
    content = []
    for message in db.get_conversation_messages(conversation_id, user_email):
        if message["role"] == "user":
            content.append(message["content"])
    
    content = content[:4]
    
    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash-lite", 
        temperature=0 
    )
    
    try:
        combined_prompt = prompt.format_messages(conversation_text=content)
        title = llm.invoke(combined_prompt).content
        return title if title != "No Title Yet" else "New Conversation"
    
    except Exception as e:
        return "New Conversation"  