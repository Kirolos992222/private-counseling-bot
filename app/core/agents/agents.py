from langchain_core.messages import HumanMessage
from app.core.src.models import *
from app.core.src.prompts import *
from app.core.retrievers.retrievers import *
from dotenv import load_dotenv
import asyncio
from utils.logging_info import get_logger
from .llms import llm_4o, llm_google_flash, llm_google_pro
from app.config import vectorstore_config as config
from ..retrievers.search_params import child_parent_retriever_search_params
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
                formatted_messages.append(f"\n {'='*100} \n")
        else:
            # For AI messages, use summary if available, otherwise use content
            summary = getattr(msg, "summary", "") if hasattr(msg, "summary") else ""
            content = msg.content if hasattr(msg, "content") else str(msg)
            text_to_use = summary if summary.strip() else content
            formatted_messages.append(f"AI: {text_to_use}")
            formatted_messages.append(f"\n {'='*100} \n")
    return "\n".join(formatted_messages)


async def primo_arrivant_agent(state: State) -> str:
    """
    Handle general questions by providing a logical response.
    """
    user_input = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])

    formated_hist = format_history_with_summary(chat_history)
    print(formated_hist)
    # Todo: If the following line returned 'None', This would raise an 'AttributeError' error
    prompt = pull_prompt_from_langsmith("primo_arrivant_prompt")
    combined_prompt = prompt.format(question=user_input, chat_history=formated_hist)
    messages = [HumanMessage(content=combined_prompt)]
    try:
        full_response = ""

        # Use astream instead of invoke for streaming support
        async for chunk in llm_4o.astream(messages):
            if hasattr(chunk, "content") and chunk.content:
                full_response += chunk.content

        return {"response": full_response.strip()}
    except Exception as e:
        print(f"Error in primo_arrivant_agent: {e}")
        return None


async def rewrite_query_agent(state: State) -> dict:
    """
    Rewrite the query in the state based on the query type.
    """
    user_input = state.get("query", "")
    chat_history = state.get("messages", [])

    formated_hist = format_history_with_summary(chat_history)

    prompt = pull_prompt_from_langsmith("rewritten-query-prompt")
    combined_prompt = prompt.format(user_input=user_input, chat_history=formated_hist)
    messages = [HumanMessage(content=combined_prompt)]

    try:
        rewritten_query = await llm_google_flash.ainvoke(messages)
        return {"rewritten_query": rewritten_query.content}
    except Exception as e:
        print(f"Error in rewrite_query: {e}")
        return None


async def five_way_question_classifier_agent(state: State) -> dict:
    """
    Classify the user's query into four categories: program_selection, rules, follow_up, or general.
    """
    rewritten_query = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])

    formatted_hist = format_history_with_summary(chat_history)

    # Use structured output for more reliable classification
    classifier_llm = llm_4o.with_structured_output(FiveWayQueryClassifier)

    prompt = pull_prompt_from_langsmith("query-classifier-prompt")
    combined_prompt = prompt.format(
        rewritten_query=rewritten_query, chat_history=formatted_hist
    )
    messages = [HumanMessage(content=combined_prompt)]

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
    messages = [HumanMessage(content=combined_prompt)]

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
    combined_prompt = prompt.format(user_input=user_input, chat_history=formated_hist)
    messages = [HumanMessage(content=combined_prompt)]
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
    messages = [HumanMessage(content=combined_prompt)]
    try:
        response = llm_google_pro.invoke(messages)
        return {"response": response.content.strip()}

    except Exception as e:
        print(f"❌ Error in sg_bot_agent: {e}")
        # Return a fallback response instead of None
        return {
            "response": "I apologize, but I'm experiencing technical difficulties. Please try rephrasing your question or contact support if the issue persists."
        }


async def child_parent_retriever_agent(state: State) -> dict:
    """
    Retrieve documents based on the user's query and program type using child-parent splitting.
    """
    try:
        # Environment variable validation with fallbacks
        json_dir = config.json_dir
        if not json_dir:
            logger.error("json_dir environment variable not set")
            return {"content": []}

        embeddings_name = config.embeddings_name
        if not embeddings_name:
            logger.error("embeddings_name environment variable not set")
            return {"content": []}

        # full_collection_name = os.getenv("full_collection_name")
        # if not full_collection_name:
        #     full_collection_name = "program_selection"
        #     logger.warning(
        #         "full_collection_name not set, defaulting to 'program_selection'"
        #     )

        # specialization_collection_name = os.getenv("specialization_collection_name")
        # if not specialization_collection_name:
        #     specialization_collection_name = "specialization"
        #     logger.warning(
        #         "specialization_collection_name not set, defaulting to 'specialization'"
        #     )
        # This one can be optional, so no error if not set

        # Extract state values with proper defaults
        rewritten_query = state.get("rewritten_query", "")
        program_type = state.get("program_type", [])
        exclude_ids = state.get("excluded_ids", [])
        k = state.get("dynamic_k", 10)
        retriever_intent = state.get("retriever_intent", "NEW")

        # Debug logging
        print(f"🔍 DEBUG child_parent_retriever_agent:")
        print(f"  exclude_ids from state: {exclude_ids}")
        print(f"  type: {type(exclude_ids)}")
        print(f"  len: {len(exclude_ids) if exclude_ids else 'None'}")
        print(f"  program_type: {program_type}")
        print(f"  k: {k}")
        print(f"  retriever_intent: {retriever_intent}")

        # Validate required values
        if not rewritten_query.strip():
            logger.warning("Empty rewritten_query, returning empty results")
            return {"content": []}

        # Determine exclude flag based on intent
        exclude = True if retriever_intent == "NEW" else False

        # logger.info(
        #     f"🔍 ChildParentRetriever using json_dir: {json_dir}, "
        #     f"k: {k}, exclude: {exclude}, program_type: {program_type}, "
        #     f"full_collection: {full_collection_name}, specialization_collection: {specialization_collection_name}"
        # )

        # Initialize retriever
        retriever = ChildParentRetriever(
            os.getenv("persist_directory"),
            embeddings_name,
            json_dir,
            os.getenv("specialization_vectorstore")
        )

        search_params = child_parent_retriever_search_params(
            program_type, k, exclude_ids
        )
        print(f"Search params: {search_params}")
        
        # Perform retrieval
        print(f"🔍 DEBUG: About to call retriever.multiple_invoke with:")
        print(f"  rewritten_query: '{rewritten_query}'")
        print(f"  search_params: {search_params}")
        
        results = retriever.multiple_invoke(
            RetrieverConfig(
                rewritten_query=rewritten_query, search_params=search_params
            )
        )
        
        print(f"🔍 DEBUG: Retriever returned:")
        print(f"  results type: {type(results)}")
        print(f"  results: {results}")

        # Validate and process results
        if not results:
            logger.warning("Retriever returned None results")
            return {"content": []}

        if not isinstance(results, dict):
            logger.warning(f"Retriever returned unexpected type: {type(results)}")
            print(f"🔍 DEBUG: Unexpected results type: {type(results)}, value: {results}")
            return {"content": []}

        content = results.get("content", [])
        print(f"🔍 DEBUG: Extracted content:")
        print(f"  content type: {type(content)}")
        print(f"  content length: {len(content) if content else 'None/Empty'}")
        print(f"  content preview: {content[:2] if content else 'Empty'}")
        
        if not content:
            logger.info("No retrieval results found")
            print(f"🔍 DEBUG: Content is empty, returning empty content")
            return {"content": []}
        ids = results.get("ids", [])
        state["excluded_ids"].extend(ids)

        # Update exclude_ids list
        updated_exclude_ids = list(set(exclude_ids + ids))

        print(f"🔍 DEBUG: ID extraction summary:")
        print(f"  Original exclude_ids: {exclude_ids}")
        print(f"  New extracted IDs: {ids}")
        print(f"  Updated exclude_ids: {updated_exclude_ids}")

        return {"content": content, "excluded_ids": updated_exclude_ids}

    except FileNotFoundError as e:
        logger.error(f"File not found in child_parent_retriever_agent: {e}")
        return {"content": []}

    except json.JSONDecodeError as e:
        logger.error(f"JSON decode error in child_parent_retriever_agent: {e}")
        return {"content": []}

    except Exception as e:
        logger.error(f"❌ Unexpected error in child_parent_retriever_agent: {e}")
        return {"content": []}


async def retriever_selection_agent(state: State) -> dict:
    """
    Classify user intent to determine if they want to revisit previous results or explore new topics.
    """
    user_input = state.get("rewritten_query", "")
    chat_history = state.get("messages", [])
    formated_hist = format_history_with_summary(chat_history)
    prompt = pull_prompt_from_langsmith("retriever-selection-prompt")
    combined_prompt = prompt.format(user_input=user_input, chat_history=formated_hist)
    messages = [HumanMessage(content=combined_prompt)]

    try:
        retriever_structured_llm = llm_google_flash.with_structured_output(
            RetrieverIntentOutput
        )
        response = await retriever_structured_llm.ainvoke(messages)
        intent = response.retriever_intent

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
    combined_prompt = prompt.format(user_input=user_input, chat_history=formatted_hist)
    messages = [HumanMessage(content=combined_prompt)]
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
    combined_prompt = prompt.format(user_input=user_input, chat_history=formatted_hist)
    messages = [HumanMessage(content=combined_prompt)]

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
        "program_type": program_result,
        "dynamic_k": k_value_result,
        "retriever_intent": retriever_result,
    }.items():
        if isinstance(result, Exception):
            logger.error(f"{name} failed: {result}")
        elif result:
            combined_result.update(result)
            print(f"dict {combined_result}")

    return combined_result


async def follow_up_agent(state: State) -> dict:
    """
    Handle follow-up questions and responses.
    """
    user_input = state.get("rewritten_query")
    chat_history = state.get("messages")
    formatted_hist = format_history_with_summary(chat_history)
    prompt = pull_prompt_from_langsmith("follow-up-questions-prompt")
    combined_prompt = prompt.format(user_input=user_input, chat_history=formatted_hist)
    messages = [HumanMessage(content=combined_prompt)]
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
