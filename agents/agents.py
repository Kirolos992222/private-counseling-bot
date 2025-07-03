from src.models import State, QueryClassifier, ProgramExtractionOutput
from src.prompts import *
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    model="gpt-4o",
    temperature=0.0,
)

def rewrite_query_agent(state: State) -> str:
    """
    Rewrite the query in the state based on the query type.
    """
    user_input = state.get("query", "")
    chat_history = state.get("messages", [])

    messages = [
        SystemMessage(content=QUERY_REWRITE_PROMPT),
        HumanMessage(content=query_rewrite_extend(user_input=user_input, chat_history=chat_history))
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
    llm = llm.with_structured_output(ProgramExtractionOutput)
    user_input = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])

    messages = [
        SystemMessage(content=PROGRAM_EXTRACTION_PROMPT),
        HumanMessage(content=program_extraction_extend(user_input=user_input, chat_history=chat_history))
    ]

    try:
        response = llm.invoke(messages)
        program_type = response.content.strip()
        return {'program_type': program_type}
    except Exception as e:
        print(f"Error in extract_program_type: {e}")
        return None

def general_question_agent(state: State) -> str:
    """
    Handle general questions by providing a logical response.
    """
    user_input = state.get("query", "")
    chat_history = state.get("messages", [])

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=general_question_extend(user_input=user_input, chat_history=chat_history))
    ]
    try:
        response = llm.invoke(messages)
        return response.content.strip()
    except Exception as e:
        print(f"Error in general_question_agent: {e}")
        return None
    
def sg_bot_agent(state: State) -> str:
    """
    Handle SG Bot queries by providing a logical response.
    """
    user_input = state.get("query", "")
    chat_history = state.get("messages", [])

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=system_prompt_extend(user_input=user_input, chat_history=chat_history))
    ]
    try:
        response = llm.invoke(messages)
        return response.content.strip()
    except Exception as e:
        print(f"Error in sg_bot_agent: {e}")
        return None

def question_classifier_agent(state: State) -> QueryClassifier:
    """
    Classify the user's query into general question or program selection.
    """
    user_input = state.get("rewritten_query", "")

    messages = [
        SystemMessage(content=QUESTION_CLASSIFIER_PROMPT),
        HumanMessage(content=question_classifier_extend(user_input=user_input))
    ]

    try:
        response = llm.invoke(messages)
        return QueryClassifier(**response.content)
    except Exception as e:
        print(f"Error in question_classifier_agent: {e}")
        return None