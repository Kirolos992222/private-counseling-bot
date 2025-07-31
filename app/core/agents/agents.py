from app.core.src.models import State, ProgramExtractionOutput, RetrieverConfig
from app.core.src.prompts import *
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_openai import ChatOpenAI
from app.core.retrievers.chroma_retriever import create_retriever
from app.core.retrievers.ensemble_retriever import create_ensemble_retriever
from app.core.retrievers.child_parent_retriever import create_child_retriever, create_grande_ecole_retriever, create_vectorstore_as_retriever
from dotenv import load_dotenv
from langchain.retrievers import MergerRetriever
import json 
from collections import defaultdict
load_dotenv()

llm = ChatOpenAI(
    model="gpt-4o",
    temperature=0.0,
)

def summarize_message(message):
    """
    Summarize the conversation history for the prompt.
    """
    messages = [
        SystemMessage(content=HISTORY_SUMMARIZE_PROMPT),
        HumanMessage(content=history_summarize_extend(message))
    ]
    summary = llm.invoke(messages)
    return summary.content.strip()

def format_and_summarize_history(history):
    """
    Format the conversation history for the prompt.
    """
    history_list = []
    for msg in history:
        if isinstance(msg, HumanMessage):
            history_list.append(f"User: {msg.content}")
        elif isinstance(msg, AIMessage):
            history_list.append(f"AI_summary: {summarize_message(msg.content)}")
    history_text = "\n".join(history_list)
    return history_text

def rewrite_query_agent(state: State) -> dict:
    """
    Rewrite the query in the state based on the query type.
    """
    user_input = state.get("query", "")
    chat_history = state.get("messages", [])
    formated_hist = format_and_summarize_history(chat_history)

    messages = [
        SystemMessage(content=QUERY_REWRITE_PROMPT),
        HumanMessage(content=query_rewrite_extend(user_input=user_input, chat_history=formated_hist))
    ]

    try:
        response = llm.invoke(messages)
        rewritten_query = response.content.strip()
        return {'rewritten_query':rewritten_query}
    except Exception as e:
        print(f"Error in rewrite_query: {e}")
        return None

def extract_program_type_agent(state: State) -> ProgramExtractionOutput:
    """ 
    Extract the program type from the user's query."""
    program_extractor_llm = llm.with_structured_output(ProgramExtractionOutput)
    user_input = state.get("rewritten_query", "")
    content = state.get("content",[])
    messages = [
        SystemMessage(content=PROGRAM_EXTRACTION_PROMPT),
        HumanMessage(content=program_extraction_extend(user_input=user_input, content=content))
    ]

    try:
        response = program_extractor_llm.invoke(messages)
        program_type = response.program_type
        return {'program_type': program_type}
    except Exception as e:
        print(f"Error in extract_program_type: {e}")
        return None

def general_question_agent(state: State) -> str:
    """
    Handle general questions by providing a logical response.
    """
    user_input = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])
    formated_hist = format_and_summarize_history(chat_history)

    messages = [
        SystemMessage(content=GENERAL_SYSTEM_PROMPT),
        HumanMessage(content=general_question_extend(user_input=user_input, chat_history=formated_hist))
    ]
    try:
        response = llm.invoke(messages)
        return {"response": response.content.strip()}
    except Exception as e:
        print(f"Error in general_question_agent: {e}")
        return None
    
def sg_bot_agent(state: State) -> str:
    """
    Handle SG Bot queries by providing a logical response.
    """
    user_input = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])
    content = state.get("content", [])

    formated_hist = format_and_summarize_history(chat_history)
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=system_prompt_extend(user_input=user_input, chat_history=formated_hist, content=content))
    ]
    try:
        response = llm.invoke(messages)
        return {"response":response.content.strip()}
    except Exception as e:
        print(f"Error in sg_bot_agent: {e}")
        return None

def question_classifier_agent(state: State) -> dict:
    """
    Classify the user's query as program selection (True) or general question (False).
    """
    rewritten_query = state.get("rewritten_query", "")
    
    messages = [
        SystemMessage(content=QUESTION_CLASSIFIER_PROMPT),
        HumanMessage(content=question_classifier_extend(rewritten_query=rewritten_query))
    ]

    try:
        response = llm.invoke(messages)
        
        # Parse boolean response
        response_text = response.content.strip().lower()
        is_program_selection = response_text in ["true", "yes", "1"] or "true" in response_text
        
        return {"is_program_selection": is_program_selection}
        
    except Exception as e:
        print(f"Error in question_classifier_agent: {e}")
        return {"is_program_selection": False}  # Default to general question
    
def chroma_retriever_agent(state: State) -> list:
    """
    Retrieve documents based on the user's query and program type.
    """
    rewritten_query = state.get("rewritten_query", "")
    retriever = create_retriever(state)
    try:
        results = retriever.invoke(rewritten_query)
        return {"content": results}
    except Exception as e:
        print(f"Error in chroma_retriever_agent: {e}")
        return None
    
def ensemble_retriever_agent(state: State) -> list:
    """
    Retrieve documents based on the user's query and program type.
    """
    rewritten_query = state.get("rewritten_query", "")
    retriever = create_ensemble_retriever(state)
    try:
        results = retriever.invoke(rewritten_query)
        return {"content": results}
    except Exception as e:
        print(f"Error in chroma_retriever_agent: {e}")
        return None

def child_parent_retriever_agent(state: State) -> list:
    """
    Retrieve documents based on the user's query and program type using child-parent splitting.
    """
    rewritten_query = state.get("rewritten_query", "")
    retriever = create_child_retriever(state)
    try:
        children = retriever.invoke(rewritten_query)
        with open("data/parent_documents.json", "r") as f:
            parent_docs = json.load(f)
        ids = [doc.id for doc in children]
        print(ids)
        results = []
        for id, document in parent_docs.items():
            if id in ids:
                results.append(document)
        return {"content": results}
    except Exception as e:
        print(f"Error in child_parent_retriever_agent: {e}")
        return None
    

def merger_retriever_agent(state: State) -> list:
    """
    create a merger retriever that combines grande ecole and specialized schools.
    """
    config = RetrieverConfig()
    rewritten_query = state.get("rewritten_query", "")
    grand_ecole_retriever = create_grande_ecole_retriever(state)
    specialized_schools_retriever = create_vectorstore_as_retriever(
        config.specialized_schools_persist_directory,
        config.embeddings_name
    )
    merger_retriever = MergerRetriever(
        retrievers=[grand_ecole_retriever, specialized_schools_retriever])
    docs = defaultdict()
    try:
        children = merger_retriever.invoke(rewritten_query)
        with open("data/processed/grande_ecole_parent_documents.json", "r") as f:
                docs.update(json.load(f))
        with open("data/processed/specialized_schools_parent_documents.json", "r") as f:
                docs.update(json.load(f))
        ids = [doc.id for doc in children]
        print(ids)
        results = []
        for id, document in docs.items():
            if id in ids:
                results.append(document)
        return {"content": results}
    except Exception as e:
        print(f"Error in child_parent_retriever_agent: {e}")
        return None
