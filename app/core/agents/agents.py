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
from app.core.src.models import TopProgramIDs

logger = get_logger(__name__)
load_dotenv()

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
        rewritten_query = await llm_4o_mini.ainvoke(messages)
        return {"rewritten_query": rewritten_query.content}
    except Exception as e:
        print(f"Error in rewrite_query: {e}")
        return None


async def query_classification_agent(state: State) -> dict:
    """
    Classify the user's query into four categories: program_selection, rules, follow_up, or general.
    """
    rewritten_query = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])

    # formatted_hist = convert_db_messages_to_langchain(chat_history)

    # Use structured output for more reliable classification
    classifier_llm = llm_4o.with_structured_output(FiveWayQueryClassifier)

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
        return {"question_category": "general"}  # Default to general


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
        full_response = await streaming_helper.stream_llm_response(
            deep_seek_chat, messages
        )
        return {"response": full_response}
    except Exception as e:
        print(f"Error in general_question_agent: {e}")
        return None


async def primo_arrivant_agent(state: State) -> dict:
    user_input = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])

    # formated_hist = convert_db_messages_to_langchain(chat_history)

    try:
        prompt = pull_prompt_from_langsmith("primo_arrivant_prompt")
        combined_prompt = prompt.format(question=user_input, chat_history=chat_history)
        messages = [HumanMessage(content=combined_prompt)]

        full_response = await streaming_helper.stream_llm_response(
            deep_seek_chat, messages
        )
        return {"response": full_response}
    except Exception as e:
        logger.error(f"Error in primo_arrivant_agent: {e}")
        return {
            "response": "I'm experiencing technical difficulties. Please try again."
        }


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
        full_response = await streaming_helper.stream_llm_response(
            deep_seek_chat, messages
        )
        return {"response": full_response}
    except Exception as e:
        print(f"Error in follow_up_agent: {e}")
        return None


async def rules_agent(state: State) -> str:
    """
    Handle rules and system explanation questions.
    """
    user_input = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])

    # formatted_hist = convert_db_messages_to_langchain(chat_history)

    prompt = pull_prompt_from_langsmith("rules-agent-prompt")
    combined_prompt = prompt.format(user_input=user_input, chat_history=chat_history)
    messages = [HumanMessage(content=combined_prompt)]

    try:
        full_response = await streaming_helper.stream_llm_response(
            deep_seek_chat, messages
        )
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
    suggestion_prompt = pull_prompt_from_langsmith("suggestion_prompt")
    rules_extraction_prompt = pull_prompt_from_langsmith("rules-agent-prompt")

    program_extraction_combined_prompt = program_extraction_prompt.format(
        user_input=user_input
    )
    price_campus_extraction_combined_prompt = price_campus_extraction_prompt.format(
        user_input=user_input
    )
    retriever_selection_combined_prompt = retriever_selection_prompt.format(
        user_input=user_input, chat_history=chat_history
    )
    suggestion_combined_prompt = suggestion_prompt.format(user_input=user_input)
    rules_extraction_combined_prompt = rules_extraction_prompt.format(
        user_input=user_input, chat_history=""
    )

    program_extraction_task = llm_google_flash.with_structured_output(
        ProgramExtractionOutput
    ).ainvoke([HumanMessage(content=program_extraction_combined_prompt)])
    price_campus_extraction_task = deep_seek_chat.with_structured_output(
        PriceCampusExtraction
    ).ainvoke([HumanMessage(content=price_campus_extraction_combined_prompt)])
    retriever_selection_task = llm_google_flash.with_structured_output(
        RetrieverIntentOutput
    ).ainvoke([HumanMessage(content=retriever_selection_combined_prompt)])
    suggestion_task = llm_google_flash.ainvoke(
        [HumanMessage(content=suggestion_combined_prompt)]
    )
    rules_extraction_task = llm_google_flash.ainvoke(
        [HumanMessage(content=rules_extraction_combined_prompt)]
    )

    (
        program_result,
        price_campus_result,
        retriever_result,
        suggestion_result,
        rules_extraction_result,
    ) = await asyncio.gather(
        program_extraction_task,
        price_campus_extraction_task,
        retriever_selection_task,
        suggestion_task,
        rules_extraction_task,
        return_exceptions=True,
    )

    combined_result = {}

    for name, result in {
        "program_type": {"program_type": program_result.program_type},
        "price_campus_info": {"price_campus_info": price_campus_result},
        "retriever_intent": {"retriever_intent": retriever_result.retriever_intent},
        "suggestion": {"suggestion": suggestion_result.content},
        "rules_prompt": {"rules_prompt": rules_extraction_result.content},
    }.items():

        if isinstance(result, Exception):
            logger.error(f"{name} failed: {result}")
        elif result:
            combined_result.update(result)
            print(f"dict {combined_result}")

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
        exclude_ids = state.get("excluded_ids", [])
        price_campus_info = state.get("price_campus_info")

        # Retrieve 45 candidates (broad recall)
        k = 10
        retriever_intent = state.get("retriever_intent", "NEW")
        if retriever_intent == "NEW":
            exclude = True
        else:
            exclude = False

        retriever = ChildParentRetriever(
            os.getenv("grande_ecole"),
            os.getenv("ecole_specialisee"),
            os.getenv("specialization"),
            embeddings_name,
            json_dir,
        )

        search_params = child_parent_retriever_search_params(
            program_type, k, exclude_ids, price_campus_info
        )

        results = retriever.multiple_invoke(
            RetrieverConfig(
                rewritten_query=rewritten_query, search_params=search_params
            )
        )

        #         # Extract all retrieved docs and IDs
        #         all_docs = results.get("content", [])
        #         all_ids = results.get("ids", [])

        #         logger.info(f"Stage 1: Retrieved {len(all_docs)} candidate programs")

        #         # after getting the 45 docs,  Re-rank with GPT-4o-mini
        #         if len(all_docs) > 12:
        #             # Format docs for ranking (extract key info only)
        #             docs_for_ranking = []
        #             for i, doc in enumerate(all_docs):
        #                 # Extract first 2000 chars (program name, school, type, price)
        #                 preview = doc[:2000] if len(doc) > 2000 else doc #i'm ranking the first 2000 characters, since it contains the most important info, can be adjusted
        #                 docs_for_ranking.append(f"ID_{i}: {preview}")

        #             docs_text = "\n\n".join(docs_for_ranking[:45])  # Limit to first 45

        #             reranker_prompt = f"""Query: {rewritten_query}

        # Rank these {len(docs_for_ranking[:45])} programs by relevance to the user's query.
        # Return the top 12 most relevant program IDs (format: ID_0, ID_1, etc.).

        # Programs:
        # {docs_text}

        # Return ONLY the top 12 IDs in order of relevance (most relevant first).
        # """
        # #the query above could be moved to a prompt file or langsmith for easier editing

        #             try:
        #                 ranker_llm = llm_4o_mini.with_structured_output(TopProgramIDs)
        #                 ranking_result = await ranker_llm.ainvoke([HumanMessage(content=reranker_prompt)])

        #                 # Extract top 12 indices from ID_X format
        #                 top_indices = []
        #                 for id_str in ranking_result.top_ids[:12]:
        #                     try:
        #                         idx = int(id_str.replace("ID_", ""))
        #                         if 0 <= idx < len(all_docs):
        #                             top_indices.append(idx)
        #                     except (ValueError, AttributeError):
        #                         continue

        #                 # Get top 12 docs and their IDs
        #                 final_docs = [all_docs[i] for i in top_indices[:12]]
        #                 final_ids = [all_ids[i] for i in top_indices[:12]]

        #                 logger.info(f"Stage 2: Re-ranked to top {len(final_docs)} programs")

        #             except Exception as e:
        #                 logger.error(f"Re-ranking failed: {e}, using top 12 from retrieval")
        #                 final_docs = all_docs[:12]
        #                 final_ids = all_ids[:12]
        #         else:
        #             # If 12 or fewer docs, use all
        #             final_docs = all_docs
        #             final_ids = all_ids

        # Return final re-ranked results
        # if exclude:
        #     excluded_ids = final_ids
        # else:
        #     excluded_ids = []
        return {"content": results.get("content", []), "excluded_ids": ["1"]}

    except Exception as e:
        logger.error(f"Error in child_parent_retriever_agent: {e}")
        return {"content": [], "excluded_ids": []}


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
        full_response = await streaming_helper.stream_llm_response(llm_grok, messages)
        return {"response": full_response}

    except Exception as e:
        print(f"❌ Error in sg_bot_agent: {e}")
        # Return a fallback response instead of None
        return {
            "response": "I apologize, but I'm experiencing technical difficulties. Please try rephrasing your question or contact support if the issue persists."
        }


def relevant_docs_agent(state: State) -> dict:
    """
    Classify the user's query into four categories: program_selection, rules, follow_up, or general.
    """
    content = state.get("content", [])
    response = state.get("response", "")
    classifier_llm = deep_seek_chat.with_structured_output(DocumentMatchResponse)

    prompt = pull_prompt_from_langsmith("relevant_docs_ids")
    combined_prompt = prompt.format(response=response, documents=content)
    messages = [HumanMessage(content=combined_prompt)]

    response = classifier_llm.invoke(messages).matched_ids
    return response
