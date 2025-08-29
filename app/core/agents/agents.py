from app.core.src.models import State, ProgramExtractionOutput, KValueOutput
from app.core.src.prompts import *
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
# from app.core.retrievers.chroma_retriever import create_retriever
# from app.core.retrievers.ensemble_retriever import create_ensemble_retriever
# from app.core.retrievers.child_parent_retriever import *
from app.core.retrievers.retrievers import *
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
import json 
from utils.logging_info import get_logger
import os 

logger = get_logger(__name__)
load_dotenv()

llm = ChatOpenAI(
    model="gpt-4o",
    temperature=0.0,
)

o1_llm = ChatOpenAI(
    model="gpt-4o",
    temperature=0.5
)

llm_google = ChatGoogleGenerativeAI(
    model="gemini-2.5-pro",
    temperature=0.0
    )

def format_content(content):
    """
    Format the content for better readability.
    """
    if isinstance(content, list):
        return "\n".join([f"{item}" for item in content])
    elif isinstance(content, str):
        return content
    else:
        return str(content)

def format_history_with_summary(history):
    """
    Format the conversation history including user inputs and summarized AI responses.
    """
    formatted_messages = [] 
    
    for msg in history:
        if isinstance(msg, HumanMessage):
            formatted_messages.append(f"Human: {msg.rewritten_query if hasattr(msg, 'rewritten_query') else msg.content}")
        elif hasattr(msg, 'role'):
            # Handle dictionary format with role key
            if msg.get('role') == 'user':
                formatted_messages.append(f"Human: {msg.get('rewritten_query', '')}")
            elif msg.get('role') == 'assistant':
                # Use summary if available, otherwise use content
                summary = msg.get('summary', '')
                content = msg.get('content', '')
                text_to_use = summary if summary.strip() else content
                formatted_messages.append(f"AI: {text_to_use}")
                formatted_messages.append(f"\n {"="*100} \n")
        else:
            # For AI messages, use summary if available, otherwise use content
            summary = getattr(msg, 'summary', '') if hasattr(msg, 'summary') else ''
            content = msg.content if hasattr(msg, 'content') else str(msg)
            text_to_use = summary if summary.strip() else content
            formatted_messages.append(f"AI: {text_to_use}")
            formatted_messages.append(f"\n {"="*100} \n")
    return "\n".join(formatted_messages)

def rewrite_query_agent(state: State) -> dict:
    """
    Rewrite the query in the state based on the query type.
    """
    user_input = state.get("query", "")
    chat_history = state.get("messages", [])

    formated_hist = format_history_with_summary(chat_history)

    combined_prompt = f"{QUERY_REWRITE_PROMPT}\n\n{query_rewrite_extend(user_input=user_input, chat_history=formated_hist)}"
    messages_for_o1 = [
        HumanMessage(content=combined_prompt)
    ]    

    try:
        response = llm_google.invoke(messages_for_o1)
        rewritten_query = response.content.strip()
        return {'rewritten_query':rewritten_query}
    except Exception as e:
        print(f"Error in rewrite_query: {e}")
        return None

def extract_program_type_agent(state: State) -> dict:
    """ 
    Extract the program type from the user's query."""
    user_input = state.get("rewritten_query", "")
    rules = state.get("system_rules_context", "")

    messages = [
        SystemMessage(content=PROGRAM_EXTRACTION_PROMPT),
        HumanMessage(content=program_extraction_extend(user_input=user_input, rule=rules))
    ]

    try:
        response = llm.invoke(messages)
        response_text = response.content
        
        # Parse the response to extract program types
        # Default to all program types if parsing fails
        program_types = [
            "less selective master",
            "Mastère Spécialisé®", 
            "MSc",
            "BBA",
            "Other",
            "Bachelor",
            "Master",
            "MBA",
            "Cycle Préparatoire",
            "BTS",
            "Cycle Ingénieur",
        ]
        
        # Try to extract specific program types from the response
        if "Mastère Spécialisé" in response_text or "MS" in response_text:
            program_types = ["Mastère Spécialisé®"]
        elif "MSc" in response_text:
            program_types = ["MSc"]
        elif "BBA" in response_text:
            program_types = ["BBA"]
        elif "Bachelor" in response_text:
            program_types = ["Bachelor"]
        elif "Master" in response_text and "Mastère" not in response_text:
            program_types = ["Master"]
        elif "MBA" in response_text:
            program_types = ["MBA"]
        
        return {'program_type': program_types}
    except Exception as e:
        print(f"Error in extract_program_type: {e}")
        # Return default program types on error
        return {'program_type': [
            "less selective master",
            "Mastère Spécialisé®", 
            "MSc",
            "BBA",
            "Other",
            "Bachelor",
            "Master",
            "MBA",
            "Cycle Préparatoire",
            "BTS",
            "Cycle Ingénieur",
        ]}

def general_question_agent(state: State) -> str:
    """
    Handle general questions by providing a logical response.
    """
    user_input = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])

    formated_hist = format_history_with_summary(chat_history)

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
    
def sg_bot_agent(state: State) -> dict:
    """
    Handle SG Bot queries by providing a logical response.
    """
    user_input = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])
    content = state.get("content", [])
    rules = state.get("system_rules_context", "")

    formatted_hist = format_history_with_summary(chat_history)
    
    # Handle empty or missing content gracefully
    if not content or (isinstance(content, list) and len(content) == 0):
        formatted_content = "No specific program information found. Please provide a general response based on available knowledge."
    else:
        formatted_content = format_content(content)
    
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=system_prompt_extend(user_input=user_input, chat_history=formatted_hist, content=formatted_content, rule=rules))
    ]
    try:
        response = llm_google.invoke(messages)
        return {"response": response.content.strip()}
    except Exception as e:
        print(f"❌ Error in sg_bot_agent: {e}")
        # Return a fallback response instead of None
        return {"response": "I apologize, but I'm experiencing technical difficulties. Please try rephrasing your question or contact support if the issue persists."}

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
    
def chroma_retriever_agent(state: State) -> dict:
    """
    Retrieve documents based on the user's query and program type.
    """
    # Provide fallback values for environment variables
    directory = os.getenv("persist_directory", "data/chroma_langchain_db")
    embeddings_name = os.getenv("embeddings_name", "intfloat/e5-large-v2")
    k = int(os.getenv("k", "10"))
    
    rewritten_query = state.get("rewritten_query", "")
    filter_keyword = state.get("program_type")
    
    print(f"🔍 ChromaRetriever using directory: {directory}, embeddings: {embeddings_name}, k: {k}")
    
    try:
        retriever = FilterRetriever(directory=directory, embedding_name=embeddings_name)
        results = retriever.invoke(rewritten_query, filter_keyword=filter_keyword, k_value=k)
        
        # Ensure we return a valid result even if retrieval fails
        if results and "content" in results and results["content"]:
            print(f"✅ ChromaRetriever found {len(results['content'])} results")
            return results
        else:
            print("⚠️ Warning: No retrieval results found, returning fallback response")
            return {"content": []}
            
    except Exception as e:
        print(f"❌ Error in chroma_retriever_agent: {e}")
        # Return empty content instead of None to prevent workflow issues
        return {"content": []}
    
# def ensemble_retriever_agent(state: State) -> list:
#     """
#     Retrieve documents based on the user's query and program type.
#     """
#     rewritten_query = state.get("rewritten_query", "")
#     retriever = create_ensemble_retriever(state)
#     try:
#         results = retriever.invoke(rewritten_query)
#         return {"content": results}
#     except Exception as e:
#         print(f"Error in chroma_retriever_agent: {e}")
#         return None

# def child_parent_retriever_agent(state: State) -> list:
#     """
#     Retrieve documents based on the user's query and program type using child-parent splitting.
#     """
#     rewritten_query = state.get("rewritten_query", "")
#     full_vectorstore = 'data/vector_store/nd_intfloat_e5_large'
#     specialization_vectorstore = 'data/vector_store/specialization_intfloat_e5_large_json'
#     retriever = create_filtered_retriever(full_vectorstore, state, excluder=False)
#     specialization_retriever = create_filtered_retriever(specialization_vectorstore, state, excluder=False, child_parent_splitter=False)
#     try:
#         children = retriever.invoke(rewritten_query)
#         specialization_outputs = specialization_retriever.invoke(rewritten_query)
#         with open("data/processed/formatted_programs_with_converted_prices.json", "r") as f:
#             parent_docs = json.load(f)
#         ids = [doc.metadata['id'] for doc in children]
#         ids.extend([doc.metadata['id'] for doc in specialization_outputs])
#         results = []
#         for id, document in parent_docs.items():
#             if id in set(ids):
#                 results.append(document)
#         return {"content": results}
#     except Exception as e:
#         print(f"Error in child_parent_retriever_agent: {e}")
#         return None

def child_parent_retriever_agent(state: State) -> dict:
    """
    Retrieve documents based on the user's query and program type using child-parent splitting.
    """
    # Provide fallback values for environment variables
    json_dir = os.getenv("json_dir", "data/parent_data_with_links.json")
    embeddings_name = os.getenv("embeddings_name", "intfloat/e5-large-v2")
    
    rewritten_query = state.get("rewritten_query", "")
    program_type = state.get("program_type", [])
    full_vectorstore = 'data/vector_store/nd_intfloat_e5_large'
    specialization_vectorstore = 'data/vector_store/specialization_intfloat_e5_large_json'
    exclude_ids = state.get("exclude_ids", [])
    k = state.get("dynamic_k", 10)
    retriever_intent = state.get("retriever_intent")

    if retriever_intent == "NEW":
        exclude = True
    else: 
        exclude = False
        
    print(f"🔍 ChildParentRetriever using json_dir: {json_dir}, k: {k}, exclude: {exclude}")
        
    try:
        retriever = ChildParentRetriever(full_vectorstore, embeddings_name, specialization_vectorstore)
        results = retriever.multiple_invoke(rewritten_query, json_dir, k, program_type, exclude, exclude_ids)
        
        # Ensure we return a valid result
        if results and "content" in results and results["content"]:
            print(f"✅ ChildParentRetriever found {len(results['content'])} results")
            return results
        else:
            print("⚠️ Warning: No child-parent retrieval results found, returning fallback response")
            return {"content": []}
            
    except Exception as e:
        print(f"❌ Error in child_parent_retriever_agent: {e}")
        # Return empty content instead of None to prevent workflow issues  
        return {"content": []}

def merger_retriever_agent(state: State) -> list:
    """
    create a merger retriever that combines grande ecole and specialized schools.
    """
    # TODO: Fix missing retriever functions
    # grand_ecole_retriever = create_grande_ecole_retriever(state)
    # specialized_schools_retriever = create_unfiltered_retriever()
    return {"content": []}

def merger_retriever_id_excluder(state: State):
    """
    create a merger retriever that combines grande ecole and specialized schools with ID exclusion.
    """
    # TODO: Fix missing retriever functions
    # grand_ecole_retriever = create_grande_ecole_retriever(state, excluder=True, exclude_ids=exclude_ids)
    # specialized_schools_retriever = create_unfiltered_retriever(excluder=True, exclude_ids=exclude_ids)
    return {"content": []}

def retriever_selection_agent(state: State) -> dict:
    """
    Classify user intent to determine if they want to revisit previous results or explore new topics.
    """
    user_input = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])
    formated_hist = format_history_with_summary(chat_history)
    
    messages = [
        SystemMessage(content=RETRIEVER_SELECTION),
        HumanMessage(content=retriever_selection_extend(formated_hist, user_input))
    ]
    
    try:
        response = llm.invoke(messages)
        intent = response.content.strip().upper()
        
        # Validate response and default to NEW if invalid
        if intent not in ["REPEAT", "NEW"]:
            intent = "NEW"
            
        return {"retriever_intent": intent}
        
    except Exception as e:
        print(f"Error in retriever_selection_agent: {e}")
        return {"retriever_intent": "NEW"}  # Default to NEW on error

def four_way_question_classifier_agent(state: State) -> dict:
    """
    Classify the user's query into four categories: program_selection, rules, follow_up, or general.
    """
    
    rewritten_query = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])

    formatted_hist = format_history_with_summary(chat_history)

    # Use regular LLM instead of structured output to avoid serialization issues
    messages = [
        SystemMessage(content=FOUR_WAY_CLASSIFIER_PROMPT + 
                     "\n\nPlease respond with ONLY one of these four categories: program_selection, rules, follow_up, general"),
        HumanMessage(content=four_way_classifier_extend(rewritten_query=rewritten_query, chat_history=formatted_hist))
    ]

    try:
        response = llm.invoke(messages)
        content = response.content.strip().lower()
        
        # Map response to valid categories
        if "program_selection" in content:
            category = "program_selection"
        elif "rules" in content:
            category = "rules"
        elif "follow_up" in content:
            category = "follow_up"
        else:
            category = "general"
            
        return {"question_category": category}
        
    except Exception as e:
        print(f"Error in four_way_question_classifier_agent: {e}")
        return {"question_category": "general"}  # Default to general

def rules_agent(state: State) -> str:
    """
    Handle rules and system explanation questions.
    """
    user_input = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])

    formatted_hist = format_history_with_summary(chat_history)

    messages = [
        SystemMessage(content=RULES_SYSTEM_PROMPT),
        HumanMessage(content=rules_prompt_extend(user_input=user_input, chat_history=formatted_hist))
    ]
    try:
        response = llm.invoke(messages)
        return {"response": response.content.strip()}
    except Exception as e:
        logger.error(f"Error in rules_agent: {e}")
        return None
    
def k_value_generator_agent(state: State) -> dict:
    """
    Generate optimal k value based on user query analysis.
    """
    user_input = state.get("rewritten_query", state.get("query", ""))
    chat_history = state.get("messages", [])
    formatted_hist = format_history_with_summary(chat_history)

    messages = [
        SystemMessage(content=K_VALUE_GENERATION_PROMPT + "\n\nRespond with ONLY a number between 1 and 50 for the k value."),
        HumanMessage(content=k_value_prompt_extend(user_input=user_input, chat_history=formatted_hist))
    ]
    
    try:
        response = llm.invoke(messages)
        response_text = response.content.strip()
        
        # Try to extract a number from the response
        import re
        numbers = re.findall(r'\d+', response_text)
        
        if numbers:
            k_value = int(numbers[0])
            # Ensure k_value is within valid range
            k_value = max(1, min(50, k_value))
        else:
            # Fallback based on query characteristics
            if len(user_input.split()) > 20:  # Long, detailed query
                k_value = 15
            elif "specific" in user_input.lower() or "exact" in user_input.lower():
                k_value = 8
            else:
                k_value = 12
        
        return {"dynamic_k": k_value}
        
    except Exception as e:
        print(f"Error in k_value_generator_agent: {e}")
        # Fallback to default k value
        return {"dynamic_k": 12}

def follow_up_agent(state: State) -> dict:
    """
    Handle follow-up questions and responses.
    """
    user_input = state.get("rewritten_query", "")

    messages = [
        SystemMessage(content=FOLLOW_UP_PROMPT),
        HumanMessage(content=follow_up_prompt_extend(user_input=user_input))
    ]
    try:
        response = llm_google.invoke(messages)
        return {"response": response.content.strip()}
    except Exception as e:
        print(f"Error in follow_up_agent: {e}")
        return None
