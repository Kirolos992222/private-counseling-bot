from app.core.agents.agents import *
from langchain_core.messages import HumanMessage
from .models import *
from langgraph.graph import StateGraph, START, END
from langsmith import traceable
from langsmith.run_helpers import get_current_run_tree
from typing import Optional, List
from utils.formatting_utils import chat_formatter


def concatenate_strings(outputs: list):
    """
    Concatenate streaming outputs into a single string.
    Handles various output types from streaming generators.
    """
    if not outputs:
        return ""

    result = []
    for output in outputs:
        if isinstance(output, str):
            result.append(output)
        elif isinstance(output, dict):
            # Skip the completion marker completely
            if "__stream_complete__" not in output:
                result.append(str(output))
        else:
            result.append(str(output))

    return "".join(result)


class WorkFlow:

    def __init__(self):
        self.rewrite_query_agent = rewrite_query_agent
        self.general_question_agent = general_question_agent
        self.sg_bot_agent = sg_bot_agent
        self.rules_agent = rules_agent
        self.follow_up_agent = follow_up_agent
        self.five_way_question_classifier_agent = five_way_question_classifier_agent
        self.async_parallel_program_extractor_k_value_agent_retriever_selection = (
            async_parallel_program_extractor_k_value_agent_retriever_selection
        )
        self.primo_arrivant_agent = primo_arrivant_agent
        self.child_parent_retriever_agent = child_parent_retriever_agent
        self.graph = self._build_graph()
        self.current_run_id = None

    def _build_graph(self):
        graph = StateGraph(State)

        # Add nodes
        graph.add_node("rewrite_query", self.rewrite_query_agent)
        graph.add_node("general_question", self.general_question_agent)
        graph.add_node("rules", self.rules_agent)
        graph.add_node("follow_up", self.follow_up_agent)
        graph.add_node("five_way_classifier", self.five_way_question_classifier_agent)
        graph.add_node("child_parent_retriever", self.child_parent_retriever_agent)
        graph.add_node(
            "async_parallel_program_extractor_k_value",
            self.async_parallel_program_extractor_k_value_agent_retriever_selection,
        )
        graph.add_node("sg_bot", self.sg_bot_agent)
        graph.add_node("primo_arrivant_agent", self.primo_arrivant_agent)

        # Connect nodes
        graph.add_edge(START, "rewrite_query")
        graph.add_edge("rewrite_query", "five_way_classifier")

        # Five-way conditional routing
        graph.add_conditional_edges(
            "five_way_classifier",
            lambda state: state.get("question_category", "general"),
            {
                "program_selection": "async_parallel_program_extractor_k_value",
                "rules": "rules",
                "follow_up": "follow_up",
                "general": "general_question",
                "primo_arrivant": "primo_arrivant_agent",
            },
        )

        graph.add_edge("primo_arrivant_agent", END)
        graph.add_edge("general_question", END)
        graph.add_edge("rules", END)
        graph.add_edge("follow_up", END)

        graph.add_edge(
            "async_parallel_program_extractor_k_value", "child_parent_retriever"
        )
        graph.add_edge("child_parent_retriever", "sg_bot")
        graph.add_edge("sg_bot", END)

        return graph.compile()

    @traceable(name="Counseling-Bot", reduce_fn=concatenate_strings)
    async def stream_workflow(
        self,
        user_message,
        excluded_ids: list = None,
        conversation_messages: Optional[List] = None,
    ):
        """
        Stream user message processing through the compiled graph.
        Only yields string content chunks - metadata is stored in instance attributes.
        Returns the run_id when streaming is complete.
        """
        try:

            # Define nodes that can stream
            STREAMING_NODES = [
                "general_question",
                "rules",
                "follow_up",
                "sg_bot",
                "primo_arrivant_agent",
            ]

            # Try to get current run_id from tracing context
            current_run = get_current_run_tree()
            self.current_run_id = str(current_run.id) if current_run else None

            # Handle conversation messages safely
            all_messages = []
            if conversation_messages and isinstance(conversation_messages, list):
                # Convert database format to LangChain messages
                converted_messages = chat_formatter.convert_db_messages_to_langchain(conversation_messages)
                all_messages.extend(converted_messages)

            # Extract query text - this is the critical part
            query_text = ""

            # ONLY accept strings for user_message
            if isinstance(user_message, str) and user_message.strip():
                query_text = user_message.strip()
            else:
                # This should not happen if ChatService is working correctly
                raise ValueError(
                    f"user_message must be a string, got {type(user_message)}: {repr(user_message)}"
                )

            # Create HumanMessage with the string content
            try:
                current_user_msg = HumanMessage(content=query_text)
                all_messages.append(current_user_msg)
            except Exception as e:
                print(f"ERROR creating HumanMessage with content: '{query_text}'")
                raise e

            # Make defensive copy to prevent input mutation
            safe_excluded_ids = (excluded_ids or []).copy()
            
            print(f"Initial excluded_ids: {excluded_ids}")
            print(f"DEBUG workflow initial state:")
            print(f"  excluded_ids parameter: {excluded_ids}")
            print(f"  type: {type(excluded_ids)}")
            print(f"  len: {len(excluded_ids) if excluded_ids else 'None'}")
            
            initial_state = State(
                query=query_text,
                messages=all_messages,
                excluded_ids=safe_excluded_ids,
            )

            # Track state changes in instance attributes
            self.rewritten_query = None
            self.current_exclude_ids = safe_excluded_ids.copy()
            content_yielded = False

            # Stream events from whichever node executes based on routing
            async for event in self.graph.astream_events(initial_state, version="v1"):
                # Capture streaming from whichever endpoint node runs
                if (
                    event["event"] == "on_chat_model_stream"
                    and event["metadata"].get("langgraph_node") in STREAMING_NODES
                ):
                    chunk = event["data"]["chunk"]
                    if hasattr(chunk, "content") and chunk.content:
                        content_yielded = True
                        yield chunk.content  # Only yield strings

                # Capture state changes for tracking
                elif event["event"] == "on_chain_end" and event["metadata"].get(
                    "langgraph_node"
                ):
                    node_data = event["data"].get("output", {})
                    if isinstance(node_data, dict):
                        if "excluded_ids" in node_data:
                            self.current_exclude_ids = node_data["excluded_ids"]
                        if "rewritten_query" in node_data:
                            self.rewritten_query = node_data["rewritten_query"]

            # Store final metadata in instance attributes (don't yield)
            self.stream_completed = content_yielded

            # Yield completion marker instead of run_id string
            if content_yielded:
                yield {"__stream_complete__": True}

        except Exception as e:
            print(f"ERROR in stream_workflow: {str(e)}")
            print(f"user_message: {repr(user_message)}")
            print(f"type: {type(user_message)}")
            raise e
    def get_stream_metadata(self):
        metadata = {
            "completed": getattr(self, "stream_completed", False),
            "run_id": self.current_run_id,
            "rewritten_query": self.rewritten_query,
            "excluded_ids": self.current_exclude_ids.copy() if self.current_exclude_ids else [],
        }
        
        print(f"DEBUG get_stream_metadata returning:")
        print(f"  completed: {metadata['completed']}")
        print(f"  excluded_ids: {metadata['excluded_ids']}")
        print(f"  rewritten_query: {metadata['rewritten_query']}")
        
        return metadata

bot = WorkFlow()
