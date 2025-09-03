from app.core.agents.agents import (rewrite_query_agent, 
extract_program_type_agent, 
general_question_agent,
sg_bot_agent,
child_parent_retriever_agent,
retriever_selection_agent,
chroma_retriever_agent, 
four_way_question_classifier_agent,
follow_up_agent,
rules_agent,
k_value_generator_agent, 
async_parallel_program_extractor_k_value_agent_retriever_selection
)
from langchain_core.messages import HumanMessage
from .models import *
from langgraph.graph import StateGraph, START, END
from langsmith import traceable
from langsmith.run_helpers import get_current_run_tree
from typing import Optional, List, Dict, Any
from datetime import datetime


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
            # Skip the completion marker
            if "__stream_complete__" not in output:
                result.append(str(output))
        else:
            result.append(str(output))

    return "".join(result)


class WorkFlow:

    def __init__(self):
        self.rewrite_query_agent = rewrite_query_agent
        self.extract_program_type_agent = extract_program_type_agent
        self.general_question_agent = general_question_agent
        self.sg_bot_agent = sg_bot_agent
        self.rules_agent = rules_agent
        self.follow_up_agent = follow_up_agent
        self.retriever_selection_agent = retriever_selection_agent
        self.four_way_question_classifier_agent = four_way_question_classifier_agent
        self.async_parallel_program_extractor_k_value_agent_retriever_selection = async_parallel_program_extractor_k_value_agent_retriever_selection
        self.graph = self._build_graph()
        self.current_run_id = None

    def _build_graph(self):
        graph = StateGraph(State)

       # Add nodes
        graph.add_node("rewrite_query", self.rewrite_query_agent)
        graph.add_node("extract_program_type", self.extract_program_type_agent)
        graph.add_node("general_question", self.general_question_agent)
        graph.add_node("rules", self.rules_agent)
        graph.add_node("follow_up", self.follow_up_agent)
        graph.add_node("four_way_classifier", four_way_question_classifier_agent)
        graph.add_node("k_value_generator", k_value_generator_agent)
        graph.add_node("retriever_selection", retriever_selection_agent)
        graph.add_node("child_parent_retriever", child_parent_retriever_agent) 
        graph.add_node("sg_bot", self.sg_bot_agent)
        
        # Connect nodes
        graph.add_edge(START, "rewrite_query")
        graph.add_edge("rewrite_query", "four_way_classifier")
        
        # Four-way conditional routing
        graph.add_conditional_edges(
            "four_way_classifier",
            lambda state: state.get("question_category", "general"),
            {
                "program_selection": "extract_program_type",   # Continue in program selection flow
                "rules": "rules",                             # Route to rules explanation
                "follow_up": "follow_up",                     # Route to follow-up agent
                "general": "general_question"                 # Route to general LLM
            }
        )
        
        # End nodes for rules, follow_up, and general questions
        graph.add_edge("general_question", END)
        graph.add_edge("rules", END)
        graph.add_edge("follow_up", END)
        
        # Continue with program selection flow
        graph.add_edge("extract_program_type", "k_value_generator")
        graph.add_edge("k_value_generator", "retriever_selection")
        graph.add_edge("retriever_selection", "child_parent_retriever")
        graph.add_edge("child_parent_retriever", "sg_bot")
        graph.add_edge("sg_bot", END)

        return graph.compile()

    
    # async def stream_workflow(
    #     self,
    #     user_message: str,
    #     conversation_history: Optional[List[Dict[str, Any]]] = None,
    #     conversation_id: Optional[str] = None,
    #     current_user: Optional[str] = None,
    #     db_manager = None,
    # ):
    #     """
    #     Stream user message processing through the compiled graph.
    #     Streams from whichever endpoint node executes based on routing decision.
    #     Returns a generator that yields content chunks and run_id as the final item.
    #     """
    #     # Define nodes that can stream (only one will execute per request)
    #     STREAMING_NODES = ["general_question", "rules", "follow_up", "sg_bot"]
        
    #     conversation_history = conversation_history or []

    #     # Try to get current run_id - it should be set by the tracing_context wrapper
    #     current_run = get_current_run_tree()
    #     self.current_run_id = str(current_run.id) if current_run else None
        
    #     # If we don't have a run_id, the tracing context isn't set up properly
    #     if not self.current_run_id:
    #         pass  # Tracing context not properly initialized

    #     # Load existing exclude_ids from conversation if available
    #     existing_exclude_ids = []
    #     if db_manager and conversation_id and current_user['_id']:
    #         try:
    #             conversation = db_manager.get_conversation(conversation_id, current_user['_id'])
    #             if conversation and "exclude_ids" in conversation:
    #                 existing_exclude_ids = conversation["exclude_ids"]
    #         except Exception as e:
    #             pass  # Error loading exclude_ids

    #     initial_state = State(
    #         query=user_message,
    #         messages=conversation_history,
    #         conversation_id=conversation_id,
    #         user_id=current_user['_id'],
    #         exclude_ids=existing_exclude_ids,
    #     )

    #     # Store a reference to track state changes
    #     current_exclude_ids = existing_exclude_ids.copy()
    #     rewritten_query = None
    #     content_yielded = False
        
    #     # Stream events from whichever node executes based on routing
    #     async for event in self.graph.astream_events(initial_state, version="v1"):
    #         # Capture streaming from whichever endpoint node runs
    #         if (event["event"] == "on_chat_model_stream" and 
    #             event["metadata"].get("langgraph_node") in STREAMING_NODES):
                
    #             chunk = event["data"]["chunk"]
    #             if hasattr(chunk, 'content') and chunk.content:
    #                 content_yielded = True
    #                 yield chunk.content
            
    #         # Also capture state changes for exclude_ids tracking
    #         elif event["event"] == "on_chain_end" and event["metadata"].get("langgraph_node"):
    #             node_data = event["data"].get("output", {})
    #             if isinstance(node_data, dict):
    #                 if "exclude_ids" in node_data:
    #                     current_exclude_ids = node_data["exclude_ids"]
    #                 if "rewritten_query" in node_data:
    #                     rewritten_query = node_data["rewritten_query"]

    #     # Save updated exclude_ids back to conversation
    #     if db_manager and conversation_id and current_user['_id']:
    #         try:
    #             if current_exclude_ids != existing_exclude_ids:
    #                 db_manager.update_conversation_exclude_ids(conversation_id, current_user['_id'], current_exclude_ids)
    #         except Exception as e:
    #             pass  # Error saving exclude_ids
        
    #     # Yield the run_id as the final item if content was yielded
    #     if content_yielded:
    #         # Yield a special completion marker with run_id and rewritten_query
    #         yield {"__stream_complete__": True, "run_id": self.current_run_id, "rewritten_query": rewritten_query}
    # @traceable(name="Counseling-Bot", reduce_fn=concatenate_strings)

    @traceable(name="Counseling-Bot", reduce_fn=concatenate_strings)
    async def stream_workflow(
        self,
        user_message,  # Remove type hint to see what's actually passed
        excluded_ids: list = None,
        conversation_messages: Optional[List] = None,
    ):
        """
        Stream user message processing through the compiled graph.
        Only yields string content chunks - metadata is stored in instance attributes.
        """
        try:
            # Debug logging
            print(f"DEBUG WorkFlow received:")
            print(f"  user_message type: {type(user_message)}")
            print(f"  user_message value: {repr(user_message)}")
            
            # Define nodes that can stream
            STREAMING_NODES = ["general_question", "rules", "follow_up", "sg_bot"]
            
            # Try to get current run_id from tracing context
            current_run = get_current_run_tree()
            self.current_run_id = str(current_run.id) if current_run else None
            
            # Handle conversation messages safely
            all_messages = []
            if conversation_messages and isinstance(conversation_messages, list):
                # Only add valid message objects
                for msg in conversation_messages:
                    if hasattr(msg, 'content') and hasattr(msg, '__class__'):
                        all_messages.append(msg)
            
            # Extract query text - this is the critical part
            query_text = ""
            
            # ONLY accept strings for user_message
            if isinstance(user_message, str) and user_message.strip():
                query_text = user_message.strip()
            else:
                # This should not happen if ChatService is working correctly
                raise ValueError(f"user_message must be a string, got {type(user_message)}: {repr(user_message)}")
            
            # Create HumanMessage with the string content
            try:
                current_user_msg = HumanMessage(content=query_text)
                all_messages.append(current_user_msg)
            except Exception as e:
                print(f"ERROR creating HumanMessage with content: '{query_text}'")
                raise e
            
            print(f"DEBUG Final query_text: '{query_text}'")
            print(f"DEBUG Total messages: {len(all_messages)}")
            
            initial_state = State(
                query=query_text,
                messages=all_messages,
                exclude_ids=excluded_ids or [],
            )
            
            # Track state changes in instance attributes
            self.rewritten_query = None
            self.current_exclude_ids = excluded_ids or []
            content_yielded = False
            
            # Stream events from whichever node executes based on routing
            async for event in self.graph.astream_events(initial_state, version="v1"):
                # Capture streaming from whichever endpoint node runs
                if (
                    event["event"] == "on_chat_model_stream"
                    and event["metadata"].get("langgraph_node") in STREAMING_NODES
                ):
                    chunk = event["data"]["chunk"]
                    if hasattr(chunk, 'content') and chunk.content:
                        content_yielded = True
                        yield chunk.content  # Only yield strings
                
                # Capture state changes for tracking
                elif event["event"] == "on_chain_end" and event["metadata"].get("langgraph_node"):
                    node_data = event["data"].get("output", {})
                    if isinstance(node_data, dict):
                        if "exclude_ids" in node_data:
                            self.current_exclude_ids = node_data["exclude_ids"]
                        if "rewritten_query" in node_data:
                            self.rewritten_query = node_data["rewritten_query"]
            
            # Store final metadata in instance attributes (don't yield)
            self.stream_completed = content_yielded
            print(f"🔍 Final state check:")
            print(f"  Original messages count: {len(conversation_messages or [])}")
            print(f"  Messages after workflow: {len(all_messages)}")
            
        except Exception as e:
            print(f"ERROR in stream_workflow: {str(e)}")
            print(f"user_message: {repr(user_message)}")
            print(f"type: {type(user_message)}")
            raise e

    def get_stream_metadata(self):
        """Get metadata from the last stream run"""
        return {
            "run_id": getattr(self, 'current_run_id', None),
            "rewritten_query": getattr(self, 'rewritten_query', None),
            "excluded_ids": getattr(self, 'current_exclude_ids', []),
            "completed": getattr(self, 'stream_completed', False)
        }
bot = WorkFlow()
