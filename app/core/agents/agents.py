from multiprocessing import context
from langchain_core.messages import HumanMessage
from app.core.src.models import *
from app.core.src.prompts import *
from app.core.retrievers.retrievers import *
from dotenv import load_dotenv
import asyncio
import os
from utils.logging_info import get_logger
from .llms import *
from utils.formatting_utils import streaming_helper, format_content
from app.config import vectorstore_config as config
from ..retrievers.search_params import child_parent_retriever_search_params

logger = get_logger(__name__)
load_dotenv()

# Cache for ChildParentRetriever to avoid recreating it on every request
_child_parent_retriever_cache = None


def get_cached_child_parent_retriever():
    """
    Get or create a cached ChildParentRetriever instance.
    This avoids the expensive 8-9s initialization on every request.

    The first call will take ~9s (loading embeddings + initializing 3 vectorstores),
    but subsequent calls will be instant.
    """
    global _child_parent_retriever_cache

    if _child_parent_retriever_cache is None:
        logger.info("🔨 Creating new ChildParentRetriever instance (first time)")
        import time

        start = time.time()

        embeddings_name = config.embeddings_name
        json_dir = config.json_dir

        if not json_dir or not embeddings_name:
            logger.error("Missing configuration: json_dir or embeddings_name")
            raise ValueError("Configuration error: missing json_dir or embeddings_name")

        _child_parent_retriever_cache = ChildParentRetriever(
            os.getenv("grande_ecole"),
            os.getenv("ecole_specialisee"),
            os.getenv("specialization"),
            embeddings_name,
            json_dir,
        )

        elapsed = time.time() - start
        logger.info(f"✅ ChildParentRetriever cached (took {elapsed:.3f}s)")
    else:
        logger.info("✅ Using cached ChildParentRetriever instance (0.000s)")

    return _child_parent_retriever_cache


# Agents
# Each agent is implemented according to its specific order in the workflow.


async def rewrite_query_agent(state: State) -> dict:
    """
    Rewrite the query in the state based on the query type.
    """
    user_input = state.get("query", "")
    chat_history = state.get("messages", [])

    # formated_hist = convert_db_messages_to_langchain(chat_history)
    prompt = pull_prompt_from_langsmith("rewritten-query-prompt")
    combined_prompt = prompt.format(user_input=user_input, chat_history=chat_history)
    messages = [HumanMessage(content=combined_prompt)]

    try:
        rewritten_query = await llm_grok.ainvoke(messages)
        return {"rewritten_query": rewritten_query.content}
    except Exception as e:
        print(f"Error in rewrite_query: {e}")
        return None


async def query_classification_agent(state: State) -> dict:
    """
    Classify the user's query into four categories: program_selection, rules, follow_up, or general.
    Uses Gemini Flash - 5x faster than DeepSeek for classification tasks.
    """
    rewritten_query = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])

    # formatted_hist = convert_db_messages_to_langchain(chat_history)

    # ✅ Use fastest model for classification (Gemini Flash instead of DeepSeek)
    classifier_llm = deep_seek_chat.with_structured_output(FiveWayQueryClassifier)

    prompt = pull_prompt_from_langsmith("query-classifier-prompt")
    combined_prompt = prompt.format(
        rewritten_query=rewritten_query, chat_history=chat_history
    )
    messages = [HumanMessage(content=combined_prompt)]

    try:
        response = await classifier_llm.ainvoke(messages)
        return {"question_category": response.question_category}

    except Exception as e:
        print(f"Error in four_way_question_classifier_agent: {e}")
        return {"question_category": "general"}


async def query_rewrite_and_classification_agent(state: State) -> dict:
    user_input = state.get("query", "")
    chat_history = state.get("messages", [])
    classifier_llm = llm_grok.with_structured_output(FiveWayQueryClassifier)
    rewrite_prompt = pull_prompt_from_langsmith("rewritten-query-prompt")
    classification_prompt = pull_prompt_from_langsmith("query-classifier-prompt")
    combined_rewite_query_prompt = rewrite_prompt.format(
        user_input=user_input, chat_history=chat_history
    )
    rewrite_messages = [HumanMessage(content=combined_rewite_query_prompt)]
    combined_classification_prompt = classification_prompt.format(
        user_input=user_input, chat_history=chat_history
    )
    classification_messages = [HumanMessage(content=combined_classification_prompt)]
    rewritten_query_task = llm_grok.ainvoke(rewrite_messages)
    classification_task = classifier_llm.ainvoke(classification_messages)
    rewritten_query, classification_result = await asyncio.gather(
        rewritten_query_task, classification_task, return_exceptions=True
    )
    combined_result = {}

    for name, result in {
        "rewritten_query": {"rewritten_query": rewritten_query.content},
        "classification_result": {
            "classification_result": classification_result.question_category
        },
    }.items():

        if isinstance(result, Exception):
            logger.error(f"{name} failed: {result}")
        elif result:
            combined_result.update(result)
    return combined_result


async def general_question_agent(state: State) -> str:
    """
    Handle general questions by providing a logical response.
    """
    user_input = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])

    # formatted_hist = convert_db_messages_to_langchain(chat_history)
    print(chat_history)
    prompt = pull_prompt_from_langsmith("general-question-prompt")
    combined_prompt = prompt.format(user_input=user_input, chat_history=chat_history)
    messages = [HumanMessage(content=combined_prompt)]
    try:
        full_response = await llm_4_1_mini.ainvoke(messages)
        return {"response": full_response}
    except Exception as e:
        print(f"Error in general_question_agent: {e}")
        return None


async def follow_up_agent(state: State) -> dict:
    """
    Handle follow-up questions and responses.
    """
    user_input = state.get("rewritten_query")
    chat_history = state.get("messages")
    # formatted_hist = convert_db_messages_to_langchain(chat_history)
    prompt = pull_prompt_from_langsmith("follow-up-questions-prompt")
    combined_prompt = prompt.format(user_input=user_input, chat_history=chat_history)
    messages = [HumanMessage(content=combined_prompt)]
    try:
        full_response = await deep_seek_chat.ainvoke(messages)
        return {"response": full_response}
    except Exception as e:
        print(f"Error in follow_up_agent: {e}")
        return None


async def rules_agent(state: State) -> str:
    """
    Handle rules and system explanation questions.
    """
    user_input = state.get("rewritten_query", "")
    # chat_history = state.get("messages", [])

    # formatted_hist = convert_db_messages_to_langchain(chat_history)

    prompt = pull_prompt_from_langsmith("rules-agent-prompt")
    combined_prompt = prompt.format(user_input=user_input)
    # messages = [HumanMessage(content=combined_prompt)]

    try:
        full_response = await deep_seek_chat.ainvoke(combined_prompt)
        return {"response": full_response}
    except Exception as e:
        logger.error(f"Error in rules_agent: {e}")
        return None


async def filter_parameters_extraction_agent(
    state: State,
) -> dict:
    """
    Async version: Run program extractor, price/campus extractor, retriever selection, and suggestion agents in parallel.
    Better for I/O-bound operations like API calls to LLMs.
    """
    user_input = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])
    # formatted_hist = convert_db_messages_to_langchain(chat_history)
    program_extraction_prompt = pull_prompt_from_langsmith("program-extraction-prompt")
    retriever_selection_prompt = pull_prompt_from_langsmith(
        "retriever-selection-prompt"
    )
    price_campus_extraction_prompt = pull_prompt_from_langsmith("price_campus_prompt")

    program_extraction_combined_prompt = program_extraction_prompt.format(
        user_input=user_input
    )
    price_campus_extraction_combined_prompt = price_campus_extraction_prompt.format(
        user_input=user_input
    )
    retriever_selection_combined_prompt = retriever_selection_prompt.format(
        user_input=user_input, chat_history=chat_history
    )

    program_extraction_task = llm_4o_mini.with_structured_output(
        ProgramExtractionOutput
    ).ainvoke([HumanMessage(content=program_extraction_combined_prompt)])

    # ✅ Use optimized DeepSeek for extraction (512 tokens instead of 4048)
    price_campus_extraction_task = deep_seek_chat_extractor.with_structured_output(
        PriceCampusExtraction
    ).ainvoke([HumanMessage(content=price_campus_extraction_combined_prompt)])

    retriever_selection_task = llm_google_flash.with_structured_output(
        RetrieverIntentOutput
    ).ainvoke([HumanMessage(content=retriever_selection_combined_prompt)])

    (
        program_result,
        price_campus_result,
        retriever_result,
    ) = await asyncio.gather(
        program_extraction_task,
        price_campus_extraction_task,
        retriever_selection_task,
        return_exceptions=True,
    )

    combined_result = {}

    for name, result in {
        "program_type": {"program_type": program_result.program_type},
        "price_campus_info": {"price_campus_info": price_campus_result},
        "retriever_intent": {"retriever_intent": retriever_result.retriever_intent},
    }.items():

        if isinstance(result, Exception):
            logger.error(f"{name} failed: {result}")
        elif result:
            combined_result.update(result)
    return combined_result


async def child_parent_retriever_agent(state: State) -> dict:
    """
    Two-Stage Retrieval: Retrieve 45 docs → Re-rank with LLM → Return top 12
    """
    try:
        json_dir = config.json_dir
        if not json_dir:
            logger.error("json_dir environment variable not set")
            return {"content": []}

        embeddings_name = config.embeddings_name
        if not embeddings_name:
            logger.error("embeddings_name environment variable not set")
            return {"content": []}

        rewritten_query = state.get("rewritten_query", "")
        program_type = state.get("program_type", [])
        excluded_ids = state.get("excluded_ids", [])
        price_campus_info = state.get("price_campus_info")

        # Retrieve 45 candidates (broad recall)
        k = 8
        retriever_intent = state.get("retriever_intent", "NEW")
        if retriever_intent == "NEW":
            exclude = True
        else:
            exclude = False

        # Use cached retriever instead of creating new one every time (saves 8-9s!)
        retriever = get_cached_child_parent_retriever()

        search_params = child_parent_retriever_search_params(
            program_type, k, excluded_ids, price_campus_info, exclude
        )

        results = retriever.multiple_invoke(
            RetrieverConfig(
                rewritten_query=rewritten_query, search_params=search_params
            )
        )
        return {
            "content": results.get("content", [])
        }  # , "excluded_ids": results.get("ids")

    except Exception as e:
        logger.error(f"Error in child_parent_retriever_agent: {e}")
        return {"content": []}


async def sg_bot_agent(state: State) -> dict:
    """
    Handle SG Bot queries by providing a logical response with streaming support.
    This will work with your existing astream_events detection.
    """
    user_input = state.get("rewritten_query")
    chat_history = state.get("messages")
    content = state.get("content")
    rules = state.get("rules_prompt", "")  # TODO: integrate rules
    suggest = state.get("suggestion", "")
    formatted_content = format_content(content)
    # formatted_hist = convert_db_messages_to_langchain(chat_history)

    prompt = pull_prompt_from_langsmith("new_system_prompt")

    combined_prompt = prompt.format(
        user_input=user_input,
        chat_history=chat_history,
        content=formatted_content,
        rules=rules,
        suggestion=suggest,
    )
    messages = [HumanMessage(content=combined_prompt)]
    try:
        full_response = await streaming_helper.stream_llm_response(
            llm_grok,
            messages,
            config={"run_name": "SG Bot Query", "metadata": {"user_query": user_input}},
        )
        return {"response": full_response}

    except Exception as e:
        print(f"❌ Error in sg_bot_agent: {e}")
        # Return a fallback response instead of None
        return {
            "response": "I apologize, but I'm experiencing technical difficulties. Please try rephrasing your question or contact support if the issue persists."
        }


def relevant_docs_agent(state: State) -> dict:
    """
    Extract relevant document IDs from response.
    Uses optimized DeepSeek with reduced tokens for faster extraction.
    """
    content = state.get("content", [])
    response = state.get("response", "")

    # ✅ Use optimized DeepSeek with 512 tokens (faster extraction)
    classifier_llm = deep_seek_chat_extractor.with_structured_output(
        DocumentMatchResponse
    )

    prompt = pull_prompt_from_langsmith("relevant_docs_ids")
    combined_prompt = prompt.format(response=response, documents=content)
    messages = [HumanMessage(content=combined_prompt)]

    response = classifier_llm.invoke(messages).matched_ids
    return {"excluded_ids": response}
