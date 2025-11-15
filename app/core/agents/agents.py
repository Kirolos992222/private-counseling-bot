  GNU nano 7.2                                                         app/core/agents/agents.py *                                                                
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

                                                  [ Error writing app/core/agents/agents.py: Permission denied ]
^G Help         ^O Write Out    ^W Where Is     ^K Cut          ^T Execute      ^C Location     M-U Undo        M-A Set Mark    M-] To Bracket  M-Q Previous
^X Exit         ^R Read File    ^\ Replace      ^U Paste        ^J Justify      ^/ Go To Line   M-E Redo        M-6 Copy        ^Q Where Was    M-W Next
