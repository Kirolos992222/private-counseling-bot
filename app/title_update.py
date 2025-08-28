from langchain_google_genai import ChatGoogleGenerativeAI
# database facade import 
# import the function that pull the prompt from langsmith "title-update-prompt"
#TODO: using it in the new api structure



def update_conversation_title(conversation_id: str, user_email: str):
        """Update conversation title based on the messages in the conversation"""
        index = 1
        content = []
        for message in db.get_conversation_messages(conversation_id, user_email):
            if message["role"] == "user":
                content.append(message["content"])
        
        llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash-lite", temperature=1)
        
        while index <= len(content):
            combined_prompt = prompt.format_messages(conversation_text=content[:index])
            new_title = llm.invoke(combined_prompt).content
            
            if new_title != "No Title Yet":
                return new_title
            
            index += 1
            
        return "No Title Yet"