from app.core.src.models import (
    State,
    ProgramExtractionOutput,
    RetrieverConfig,
    KValueOutput,
)
from app.core.src.prompts import *
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_openai import ChatOpenAI
from app.core.retrievers.chroma_retriever import create_retriever
from app.core.retrievers.ensemble_retriever import create_ensemble_retriever
from app.core.retrievers.child_parent_retriever import *
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
import json
import asyncio
import concurrent.futures
from typing import Tuple, Dict, Any
from utils.logging_info import get_logger

logger = get_logger(__name__)
load_dotenv()

llm = ChatOpenAI(
    model="gpt-4o",
    temperature=0.0,
)

o1_llm = ChatOpenAI(model="gpt-4o", temperature=0.5)

llm_google = ChatGoogleGenerativeAI(model="gemini-2.5-pro", temperature=0.0)


def formated_content(content):
    """
    Format the content for better readability.
    """
    if isinstance(content, list):
        return "\n".join([f"{item}" for item in content])
    elif isinstance(content, str):
        return content
    else:
        return str(content)


def formatted_history_with_summary(history):
    """
    Format the conversation history including user inputs and summarized AI responses.
    """
    formatted_messages = []

    for msg in history:
        if isinstance(msg, HumanMessage):
            formatted_messages.append(f"Human: {msg.content}")
        elif hasattr(msg, "role"):
            # Handle dictionary format with role key
            if msg.get("role") == "user":
                formatted_messages.append(f"Human: {msg.get('content', '')}")
            elif msg.get("role") == "assistant":
                # Use summary if available, otherwise use content
                summary = msg.get("summary", "")
                content = msg.get("content", "")
                text_to_use = summary if summary.strip() else content
                formatted_messages.append(f"AI: {text_to_use}")
                formatted_messages.append(f"\n {"="*100} \n")
        else:
            # For AI messages, use summary if available, otherwise use content
            summary = getattr(msg, "summary", "") if hasattr(msg, "summary") else ""
            content = msg.content if hasattr(msg, "content") else str(msg)
            text_to_use = summary if summary.strip() else content
            formatted_messages.append(f"AI: {text_to_use}")
            formatted_messages.append(f"\n {"="*100} \n")
    return "\n".join(formatted_messages)


async def rewrite_query_agent(state: State) -> dict:
    """
    Rewrite the query in the state based on the query type.
    """
    user_input = state.get("query", "")
    chat_history = state.get("messages", [])

    formated_hist = formatted_history_with_summary(chat_history)

    combined_prompt = f"{QUERY_REWRITE_PROMPT}\n\n{query_rewrite_extend(user_input=user_input, chat_history=formated_hist)}"
    messages_for_o1 = [HumanMessage(content=combined_prompt)]

    try:
        full_response = ""
        
        # Use astream instead of invoke for streaming support
        async for chunk in llm_google.astream(messages_for_o1):
            if hasattr(chunk, 'content') and chunk.content:
                full_response += chunk.content
        
        rewritten_query = full_response.strip()
        return {"rewritten_query": rewritten_query}
    except Exception as e:
        print(f"Error in rewrite_query: {e}")
        return None


async def extract_program_type_agent(state: State) -> ProgramExtractionOutput:
    """
    Extract the program type from the user's query."""
    program_extractor_llm = llm.with_structured_output(ProgramExtractionOutput)
    user_input = state.get("rewritten_query", "")
    rules = state.get("system_rules_context", "")

    messages = [
        SystemMessage(content=PROGRAM_EXTRACTION_PROMPT),
        HumanMessage(
            content=program_extraction_extend(user_input=user_input, rule=rules)
        ),
    ]

    try:
        response = await program_extractor_llm.ainvoke(messages)
        program_type = response.program_type
        return {"program_type": program_type}
    except Exception as e:
        print(f"Error in extract_program_type: {e}")
        return None


async def general_question_agent(state: State) -> str:
    """
    Handle general questions by providing a logical response.
    """
    user_input = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])

    formated_hist = formatted_history_with_summary(chat_history)

    messages = [
        SystemMessage(content=GENERAL_SYSTEM_PROMPT),
        HumanMessage(
            content=general_question_extend(
                user_input=user_input, chat_history=formated_hist
            )
        ),
    ]
    try:
        full_response = ""
        
        # Use astream instead of invoke for streaming support
        async for chunk in llm.astream(messages):
            if hasattr(chunk, 'content') and chunk.content:
                full_response += chunk.content
        
        return {"response": full_response.strip()}
    except Exception as e:
        print(f"Error in general_question_agent: {e}")
        return None


async def sg_bot_agent(state: State) -> dict:
    """
    Handle SG Bot queries by providing a logical response with streaming support.
    This will work with your existing astream_events detection.
    """
    user_input = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])
    content = state.get("content", [])
    rules = state.get("system_rules_context", "")

    formated_hist = formatted_history_with_summary(chat_history)
    formatted_content = formated_content(content)
    
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(
            content=system_prompt_extend(
                user_input=user_input,
                chat_history=formated_hist,
                content=formatted_content,
                rule=rules,
            )
        ),
    ]
    
    try:
        full_response = ""
        
        # Use astream instead of invoke - this will trigger "on_chat_model_stream" events
        async for chunk in llm_google.astream(messages):
            if hasattr(chunk, 'content') and chunk.content:
                full_response += chunk.content
                # The chunk will automatically be detected by your astream_events loop
        
        return {"response": full_response.strip()}
    except Exception as e:
        print(f"Error in sg_bot_agent: {e}")
        return None


async def question_classifier_agent(state: State) -> dict:
    """
    Classify the user's query as program selection (True) or general question (False).
    """
    rewritten_query = state.get("rewritten_query", "")

    messages = [
        SystemMessage(content=QUESTION_CLASSIFIER_PROMPT),
        HumanMessage(
            content=question_classifier_extend(rewritten_query=rewritten_query)
        ),
    ]

    try:
        full_response = ""
        
        # Use astream instead of invoke for streaming support
        async for chunk in llm.astream(messages):
            if hasattr(chunk, 'content') and chunk.content:
                full_response += chunk.content

        # Parse boolean response
        response_text = full_response.strip().lower()
        is_program_selection = (
            response_text in ["true", "yes", "1"] or "true" in response_text
        )

        return {"is_program_selection": is_program_selection}

    except Exception as e:
        print(f"Error in question_classifier_agent: {e}")
        return {"is_program_selection": False}  # Default to general question


async def chroma_retriever_agent(state: State) -> list:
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


async def ensemble_retriever_agent(state: State) -> list:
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


async def child_parent_retriever_agent(state: State) -> list:
    """
    Retrieve documents based on the user's query and program type using child-parent splitting.
    """
    rewritten_query = state.get("rewritten_query", "")
    full_vectorstore = "data/vector_store/nd_intfloat_e5_large"
    specialization_vectorstore = (
        "data/vector_store/specialization_intfloat_e5_large_json"
    )
    retriever = create_filtered_retriever(full_vectorstore, state, excluder=False)
    specialization_retriever = create_filtered_retriever(
        specialization_vectorstore, state, excluder=False, child_parent_splitter=False
    )
    try:
        children = retriever.invoke(rewritten_query)
        specialization_outputs = specialization_retriever.invoke(rewritten_query)
        with open(
            "data/processed/formatted_programs_with_converted_prices.json", "r"
        ) as f:
            parent_docs = json.load(f)
        ids = [doc.metadata["id"] for doc in children]
        ids.extend([doc.metadata["id"] for doc in specialization_outputs])
        results = []
        for id, document in parent_docs.items():
            if id in set(ids):
                results.append(document)
        return {"content": results}
    except Exception as e:
        print(f"Error in child_parent_retriever_agent: {e}")
        return None


async def child_parent_retriever_agent_excludeer(state: State) -> list:
    """
    Retrieve documents based on the user's query and program type using child-parent splitting.
    """
    rewritten_query = state.get("rewritten_query", "")
    exclude_ids = state.get("exclude_ids", [])
    full_vectorstore = "data/vector_store/nd_intfloat_e5_large"
    specialization_vectorstore = (
        "data/vector_store/specialization_intfloat_e5_large_json"
    )
    retriever = create_filtered_retriever(
        full_vectorstore, state, excluder=True, exclude_ids=exclude_ids
    )
    specialization_retriever = create_filtered_retriever(
        specialization_vectorstore,
        state,
        excluder=True,
        exclude_ids=exclude_ids,
        child_parent_splitter=False,
    )
    try:
        children = retriever.invoke(rewritten_query)
        specialization_outputs = specialization_retriever.invoke(rewritten_query)
        with open(
            "data/processed/formatted_programs_with_converted_prices.json", "r"
        ) as f:
            parent_docs = json.load(f)
        ids = [doc.metadata["id"] for doc in children]
        ids.extend([doc.metadata["id"] for doc in specialization_outputs])
        results = []
        for id, document in parent_docs.items():
            if id in set(ids):
                results.append(document)

        # Update exclude_ids with the current ids
        state["exclude_ids"].extend(ids)

        # Immediately save to database if we have the needed info
        conversation_id = state.get("conversation_id")
        user_id = state.get("user_id")
        if conversation_id and user_id:
            try:
                from app.db.database.manager import db

                db.update_conversation_exclude_ids(
                    conversation_id, user_id, state["exclude_ids"]
                )
            except Exception as e:
                pass  # Error saving exclude_ids

        return {"content": results, "exclude_ids": state["exclude_ids"]}
    except Exception as e:
        print(f"Error in child_parent_retriever_agent: {e}")
        return None


async def merger_retriever_agent(state: State) -> list:
    """
    create a merger retriever that combines grande ecole and specialized schools.
    """
    # TODO: Fix missing retriever functions
    # grand_ecole_retriever = create_grande_ecole_retriever(state)
    # specialized_schools_retriever = create_unfiltered_retriever()
    return {"content": []}


async def merger_retriever_id_excluder(state: State):
    """
    create a merger retriever that combines grande ecole and specialized schools with ID exclusion.
    """
    # TODO: Fix missing retriever functions
    # grand_ecole_retriever = create_grande_ecole_retriever(state, excluder=True, exclude_ids=exclude_ids)
    # specialized_schools_retriever = create_unfiltered_retriever(excluder=True, exclude_ids=exclude_ids)
    return {"content": []}


async def retriever_selection_agent(state: State) -> dict:
    """
    Classify user intent to determine if they want to revisit previous results or explore new topics.
    """
    user_input = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])
    formated_hist = formatted_history_with_summary(chat_history)

    messages = [
        SystemMessage(content=RETRIEVER_SELECTION),
        HumanMessage(content=retriever_selection_extend(formated_hist, user_input)),
    ]

    try:
        full_response = ""
        
        # Use astream instead of invoke for streaming support
        async for chunk in llm.astream(messages):
            if hasattr(chunk, 'content') and chunk.content:
                full_response += chunk.content
        
        intent = full_response.strip().upper()

        # Validate response and default to NEW if invalid
        if intent not in ["REPEAT", "NEW"]:
            intent = "NEW"

        return {"retriever_intent": intent}

    except Exception as e:
        print(f"Error in retriever_selection_agent: {e}")
        return {"retriever_intent": "NEW"}  # Default to NEW on error


async def four_way_question_classifier_agent(state: State) -> dict:
    """
    Classify the user's query into four categories: program_selection, rules, follow_up, or general.
    """
    from app.core.src.models import FourWayQueryClassifier

    rewritten_query = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])

    formated_hist = formatted_history_with_summary(chat_history)

    # Use structured output for more reliable classification
    classifier_llm = llm.with_structured_output(FourWayQueryClassifier)

    messages = [
        SystemMessage(content=FOUR_WAY_CLASSIFIER_PROMPT),
        HumanMessage(
            content=four_way_classifier_extend(
                rewritten_query=rewritten_query, chat_history=formated_hist
            )
        ),
    ]

    try:
        response = await classifier_llm.ainvoke(messages)
        return {"question_category": response.question_category}

    except Exception as e:
        print(f"Error in four_way_question_classifier_agent: {e}")
        return {"question_category": "general"}  # Default to general


async def rules_agent(state: State) -> str:
    """
    Handle rules and system explanation questions.
    """
    user_input = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])

    formated_hist = formatted_history_with_summary(chat_history)

    messages = [
        SystemMessage(content=RULES_SYSTEM_PROMPT),
        HumanMessage(
            content=rules_prompt_extend(
                user_input=user_input, chat_history=formated_hist
            )
        ),
    ]
    try:
        full_response = ""
        
        # Use astream instead of invoke for streaming support
        async for chunk in llm.astream(messages):
            if hasattr(chunk, 'content') and chunk.content:
                full_response += chunk.content
        
        return {"response": full_response.strip()}
    except Exception as e:
        logger.error(f"Error in rules_agent: {e}")
        return None


async def k_value_generator_agent(state: State) -> dict:
    """
    Generate optimal k value based on user query analysis.
    """
    user_input = state.get("rewritten_query", state.get("query", ""))
    chat_history = state.get("messages", [])
    formated_hist = formatted_history_with_summary(chat_history)

    messages = [
        SystemMessage(content=K_VALUE_GENERATION_PROMPT),
        HumanMessage(
            content=k_value_prompt_extend(
                user_input=user_input, chat_history=formated_hist
            )
        ),
    ]

    try:
        # Use structured output to ensure we get valid k value
        structured_llm = llm.with_structured_output(KValueOutput)
        response = await structured_llm.ainvoke(messages)

        return {"dynamic_k": response.k_value}

    except Exception as e:
        print(f"Error in k_value_generator_agent: {e}")
        # Fallback to default k value
        return {"dynamic_k": 12}


async def async_parallel_program_extractor_k_value_agent_retriever_selection(
    state: State,
) -> dict:
    """
    Async version: Run program extractor and k-value generator agents in parallel.
    Better for I/O-bound operations like API calls to LLMs.
    """
    program_result, k_value_result, retriever_result = await asyncio.gather(
        extract_program_type_agent(state),
        k_value_generator_agent(state),
        retriever_selection_agent(state),
        return_exceptions=True,
    )

    combined_result = {}
    for name, result in {
        "Program extraction": program_result,
        "K-value generation": k_value_result,
        "Retriever selection": retriever_result,
    }.items():
        if isinstance(result, Exception):
            logger.error(f"{name} failed: {result}")
        elif result:
            combined_result.update(result)

    return combined_result


async def follow_up_agent(state: State) -> dict:
    """
    Handle follow-up questions and responses.
    """
    user_input = state.get("rewritten_query", "")

    messages = [
        SystemMessage(content=FOLLOW_UP_PROMPT),
        HumanMessage(content=follow_up_prompt_extend(user_input=user_input)),
    ]
    try:
        full_response = ""
        
        # Use astream instead of invoke for streaming support
        async for chunk in llm_google.astream(messages):
            if hasattr(chunk, 'content') and chunk.content:
                full_response += chunk.content
        
        return {"response": full_response.strip()}
    except Exception as e:
        print(f"Error in follow_up_agent: {e}")
        return None
