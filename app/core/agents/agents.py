from langchain_core.messages import HumanMessage, SystemMessage
from app.core.src.models import (
    State,
    ProgramExtractionOutput,
    KValueOutput,
    FourWayQueryClassifier,
)
from app.core.src.prompts import *
from app.core.retrievers.retrievers import *
from dotenv import load_dotenv
import asyncio
from utils.logging_info import get_logger
import os
from .llms import llm_4o, llm_google_flash, llm_google_pro

logger = get_logger(__name__)
load_dotenv()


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
            formatted_messages.append(
                f"Human: {msg.rewritten_query if hasattr(msg, 'rewritten_query') else msg.content}"
            )
        elif hasattr(msg, "role"):
            # Handle dictionary format with role key
            if msg.get("role") == "user":
                formatted_messages.append(f"Human: {msg.get('rewritten_query', '')}")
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

    formated_hist = format_history_with_summary(chat_history)

    prompt = pull_prompt_from_langsmith("rewritten-query-prompt")
    combined_prompt = prompt.format(
        user_input=user_input, chat_history=formated_hist
    )
    messages = [
        HumanMessage(content=combined_prompt)
    ]   
    # messages_for_o1 = [HumanMessage(content=combined_prompt)]

    try:
        full_response = ""

        # Use astream instead of invoke for streaming support
        async for chunk in llm_google_flash.astream(messages):
            if hasattr(chunk, "content") and chunk.content:
                full_response += chunk.content

        rewritten_query = full_response.strip()
        return {"rewritten_query": rewritten_query}
    except Exception as e:
        print(f"Error in rewrite_query: {e}")
        return None


async def four_way_question_classifier_agent(state: State) -> dict:
    """
    Classify the user's query into four categories: program_selection, rules, follow_up, or general.
    """
    rewritten_query = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])

    formatted_hist = format_history_with_summary(chat_history)

    # Use structured output for more reliable classification
    classifier_llm = llm_google_flash.with_structured_output(FourWayQueryClassifier)

    prompt = pull_prompt_from_langsmith("query-classifier-prompt")
    combined_prompt = prompt.format(
        rewritten_query=rewritten_query, chat_history=formatted_hist
    )
    messages = [
        HumanMessage(content=combined_prompt)
    ]

    try:
        response = await classifier_llm.ainvoke(messages)
        return {"question_category": response.question_category}

    except Exception as e:
        print(f"Error in four_way_question_classifier_agent: {e}")
        return {"question_category": "general"}  # Default to general


async def extract_program_type_agent(state: State) -> ProgramExtractionOutput:
    """
    # Extract the program type from the user's query."""
    user_input = state.get("rewritten_query", "")

    prompt = pull_prompt_from_langsmith("program-extraction-prompt")
    combined_prompt = prompt.format(user_input=user_input)
    messages = [
        HumanMessage(content=combined_prompt)
    ]

    try:
        program_type_llm = llm_google_flash.with_structured_output(
            ProgramExtractionOutput
        )

        response = await program_type_llm.ainvoke(messages)
        program_type = response.program_type
        return {"program_type": program_type}
    except Exception as e:
        print(f"Error in extract_program_type: {e}")
        # Return default program types on error
        return {
            "program_type": [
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
        }


async def general_question_agent(state: State) -> str:
    """
    Handle general questions by providing a logical response.
    """
    user_input = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])

    formated_hist = format_history_with_summary(chat_history)
    print(formated_hist)
    prompt = pull_prompt_from_langsmith("general-question-prompt")
    combined_prompt = prompt.format(
        user_input=user_input, chat_history=formated_hist
    )
    messages = [
        HumanMessage(content=combined_prompt)
    ]
    try:
        full_response = ""

        # Use astream instead of invoke for streaming support
        async for chunk in llm_4o.astream(messages):
            if hasattr(chunk, "content") and chunk.content:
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
    user_input = state.get("rewritten_query")
    chat_history = state.get("messages")
    content = state.get("content")

    formatted_hist = format_history_with_summary(chat_history)
    formatted_content = format_content(content)

    prompt = pull_prompt_from_langsmith("system-prompt")

    combined_prompt = prompt.format(
        user_input=user_input, chat_history=formatted_hist, content=formatted_content
    )
    messages = [
        HumanMessage(content=combined_prompt)
    ]
    try:
        response = llm_google_pro.invoke(messages)
        return {"response": response.content.strip()}

    except Exception as e:
        print(f"❌ Error in sg_bot_agent: {e}")
        # Return a fallback response instead of None
        return {
            "response": "I apologize, but I'm experiencing technical difficulties. Please try rephrasing your question or contact support if the issue persists."
        }


# async def chroma_retriever_agent(state: State) -> list:
#     """
#     Retrieve documents based on the user's query and program type.
#     """
#     rewritten_query = state.get("rewritten_query", "")
#     retriever = create_retriever(state)
#     try:
#         results = retriever.invoke(rewritten_query)
#         return {"content": results}
#     except Exception as e:
#         print(f"Error in chroma_retriever_agent: {e}")
#         return None



async def child_parent_retriever_agent(state: State) -> dict:
    """
    Retrieve documents based on the user's query and program type using child-parent splitting.
    """
    try:
        # Environment variable validation with fallbacks
        json_dir = os.getenv("json_dir")
        if not json_dir:
            logger.error("json_dir environment variable not set")
            return {"content": []}
        
        embeddings_name = os.getenv("embeddings_name")
        if not embeddings_name:
            logger.error("embeddings_name environment variable not set")
            return {"content": []}
        
        full_vectorstore = os.getenv("full_vectorstore")
        if not full_vectorstore:
            logger.error("full_vectorstore environment variable not set")
            return {"content": []}
        
        specialization_vectorstore = os.getenv("specialization_vectorstore")
        # This one can be optional, so no error if not set

        # Extract state values with proper defaults
        rewritten_query = state.get("rewritten_query", "")
        program_type = state.get("program_type", [])
        exclude_ids = state.get("exclude_ids", [])
        k = state.get("dynamic_k", 10)
        retriever_intent = state.get("retriever_intent", "NEW")

        # Validate required values
        if not rewritten_query.strip():
            logger.warning("Empty rewritten_query, returning empty results")
            return {"content": []}

        # Determine exclude flag based on intent
        exclude = True if retriever_intent == "NEW" else False

        logger.info(
            f"🔍 ChildParentRetriever using json_dir: {json_dir}, "
            f"k: {k}, exclude: {exclude}, program_type: {program_type}"
        )

        # Initialize retriever
        retriever = ChildParentRetriever(
            full_vectorstore, 
            embeddings_name, 
            specialization_vectorstore
        )

        # Perform retrieval
        results = retriever.multiple_invoke(
            rewritten_query=rewritten_query,
            parent_json_directory=json_dir,
            k=k,
            filter_keyword=program_type,
            exclude=exclude,
            exclude_ids=exclude_ids
        )

        # Validate and process results
        if not results:
            logger.warning("Retriever returned None results")
            return {"content": []}
        
        if not isinstance(results, dict):
            logger.warning(f"Retriever returned unexpected type: {type(results)}")
            return {"content": []}
        
        content = results.get("content", [])
        if not content:
            logger.info("No retrieval results found")
            return {"content": []}
        
        # Extract document IDs for exclude_ids tracking
        new_exclude_ids = []
        for doc in content:
            if isinstance(doc, dict):
                # For parent documents (dict format)
                doc_id = doc.get("id")
                if doc_id:
                    new_exclude_ids.append(doc_id)
            elif hasattr(doc, 'metadata'):
                # For Document objects
                doc_id = doc.metadata.get("id")
                if doc_id:
                    new_exclude_ids.append(doc_id)

        # Update exclude_ids list
        updated_exclude_ids = list(set(exclude_ids + new_exclude_ids))

        logger.info(
            f"✅ ChildParentRetriever found {len(content)} results, "
            f"added {len(new_exclude_ids)} new exclude IDs"
        )

        return {
            "content": content,
            "exclude_ids": updated_exclude_ids
        }

    except FileNotFoundError as e:
        logger.error(f"File not found in child_parent_retriever_agent: {e}")
        return {"content": []}
    
    except json.JSONDecodeError as e:
        logger.error(f"JSON decode error in child_parent_retriever_agent: {e}")
        return {"content": []}
    
    except Exception as e:
        logger.error(f"❌ Unexpected error in child_parent_retriever_agent: {e}")
        return {"content": []}


# async def child_parent_retriever_agent_excludeer(state: State) -> list:
#     """
#     Retrieve documents based on the user's query and program type using child-parent splitting.
#     """
#     rewritten_query = state.get("rewritten_query", "")
#     exclude_ids = state.get("exclude_ids", [])
#     full_vectorstore = "data/vector_store/nd_intfloat_e5_large"
#     specialization_vectorstore = (
#         "data/vector_store/specialization_intfloat_e5_large_json"
#     )
#     retriever = create_filtered_retriever(
#         full_vectorstore, state, excluder=True, exclude_ids=exclude_ids
#     )
#     specialization_retriever = create_filtered_retriever(
#         specialization_vectorstore,
#         state,
#         excluder=True,
#         exclude_ids=exclude_ids,
#         child_parent_splitter=False,
#     )
#     try:
#         children = retriever.invoke(rewritten_query)
#         specialization_outputs = specialization_retriever.invoke(rewritten_query)
#         with open(
#             "data/processed/formatted_programs_with_converted_prices.json", "r"
#         ) as f:
#             parent_docs = json.load(f)
#         ids = [doc.metadata["id"] for doc in children]
#         ids.extend([doc.metadata["id"] for doc in specialization_outputs])
#         results = []
#         for id, document in parent_docs.items():
#             if id in set(ids):
#                 results.append(document)

#         # Update exclude_ids with the current ids
#         state["exclude_ids"].extend(ids)

#         # Immediately save to database if we have the needed info
#         conversation_id = state.get("conversation_id")
#         user_id = state.get("user_id")
#         if conversation_id and user_id:
#             try:
#                 from app.db.database.manager import db

#                 db.update_conversation_exclude_ids(
#                     conversation_id, user_id, state["exclude_ids"]
#                 )
#             except Exception as e:
#                 pass  # Error saving exclude_ids

#         return {"content": results, "exclude_ids": state["exclude_ids"]}
#     except Exception as e:
#         print(f"❌ Error in child_parent_retriever_agent: {e}")
#         # Return empty content instead of None to prevent workflow issues
#         return {"content": []}


async def retriever_selection_agent(state: State) -> dict:
    """
    Classify user intent to determine if they want to revisit previous results or explore new topics.
    """
    user_input = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])
    formated_hist = format_history_with_summary(chat_history)
    prompt = pull_prompt_from_langsmith("retriever-selection-prompt")
    combined_prompt = prompt.format(
        user_input=user_input, chat_history=formated_hist
    )
    messages = [
        HumanMessage(content=combined_prompt)
    ]

    try:
        full_response = ""
        # Use astream instead of invoke for streaming support
        async for chunk in llm_google_flash.astream(messages):
            if hasattr(chunk, "content") and chunk.content:
                full_response += chunk.content

        intent = full_response.strip().upper()

        # Validate response and default to NEW if invalid
        if intent not in ["REPEAT", "NEW"]:
            intent = "NEW"

        return {"retriever_intent": intent}

    except Exception as e:
        print(f"Error in retriever_selection_agent: {e}")
        return {"retriever_intent": "NEW"}  # Default to NEW on error


async def k_value_generator_agent(state: State) -> dict:
    """
    Generate optimal k value based on user query analysis.
    """
    user_input = state.get("rewritten_query", state.get("query", ""))
    chat_history = state.get("messages", [])
    formatted_hist = format_history_with_summary(chat_history)

    prompt = pull_prompt_from_langsmith("dynamic-k-value-generation-prompt")
    combined_prompt = prompt.format(
        user_input=user_input, chat_history=formatted_hist
    )
    messages = [
        HumanMessage(content=combined_prompt)
    ]
    try:
        # Use structured output to ensure we get valid k value
        structured_llm = llm_google_flash.with_structured_output(KValueOutput)
        response = await structured_llm.ainvoke(messages)

        return {"dynamic_k": response.k_value}

    except Exception as e:
        print(f"Error in k_value_generator_agent: {e}")
        # Fallback to default k value
        return {"dynamic_k": 12}


async def rules_agent(state: State) -> str:
    """
    Handle rules and system explanation questions.
    """
    user_input = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])

    formatted_hist = format_history_with_summary(chat_history)

    prompt = pull_prompt_from_langsmith("rules-agent-prompt")
    combined_prompt = prompt.format(
        user_input=user_input, chat_history=formatted_hist
    )
    messages = [
        HumanMessage(content=combined_prompt)
    ]

    try:
        full_response = ""

        # Use astream instead of invoke for streaming support
        async for chunk in llm_4o.astream(messages):
            if hasattr(chunk, "content") and chunk.content:
                full_response += chunk.content

        return {"response": full_response.strip()}
    except Exception as e:
        logger.error(f"Error in rules_agent: {e}")
        return None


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
    user_input = state.get("rewritten_query")
    chat_history = state.get("messages")
    formatted_hist = format_history_with_summary(chat_history)
    print(formatted_hist)
    print(chat_history)
    prompt = pull_prompt_from_langsmith("follow-up-questions-prompt")
    combined_prompt = prompt.format(
        user_input=user_input, chat_history=formatted_hist
    )
    messages = [
        HumanMessage(content=combined_prompt)
    ]
    try:
        full_response = ""

        # Use astream instead of invoke for streaming support
        async for chunk in llm_google_pro.astream(messages):
            if hasattr(chunk, "content") and chunk.content:
                full_response += chunk.content

        return {"response": full_response.strip()}
    except Exception as e:
        print(f"Error in follow_up_agent: {e}")
        return None
