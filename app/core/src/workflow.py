from app.core.agents.agents import *
from langchain_core.messages import HumanMessage
from .models import *
from langgraph.graph import StateGraph, START, END
from langsmith import traceable
from langsmith.run_helpers import get_current_run_tree
from typing import Optional, List
from utils.formatting_utils import convert_db_messages_to_langchain
import json
import re


class WorkFlow:

    def __init__(self):
        self.rewrite_query_agent = rewrite_query_agent
        self.general_question_agent = general_question_agent
        self.sg_bot_agent = sg_bot_agent
        self.rules_agent = rules_agent
        self.follow_up_agent = follow_up_agent
        self.query_classification_agent = query_classification_agent
        self.filter_parameters_extraction_agent = filter_parameters_extraction_agent
        self.child_parent_retriever_agent = child_parent_retriever_agent
        # self.relevant_docs_id = relevant_docs_agent
        self.graph = self._build_graph()
        self.current_run_id = None

    def _build_graph(self):
        graph = StateGraph(State)

        # Add nodes
        # graph.add_node("rewrite_query", self.rewrite_query_agent)
        # graph.add_node("query_classification", self.query_classification_agent)
        graph.add_node("rewrite_query_agent", self.rewrite_query_agent)
        graph.add_node("query_classification_agent", self.query_classification_agent)
        graph.add_node("general_question", self.general_question_agent)
        graph.add_node("rules", self.rules_agent)
        graph.add_node("follow_up", self.follow_up_agent)
        graph.add_node("child_parent_retriever", self.child_parent_retriever_agent)
        graph.add_node(
            "filter_parameters_extraction", self.filter_parameters_extraction_agent
        )
        graph.add_node("sg_bot", self.sg_bot_agent)
        # graph.add_node("relevant_docs_id", self.relevant_docs_id)

        # Connect nodes
        graph.add_edge(START, "rewrite_query_agent")
        graph.add_edge("rewrite_query_agent", "query_classification_agent")
        # Five-way conditional routing
        graph.add_conditional_edges(
            "query_classification_agent",  # Analyzes and categorizes the user's question
            lambda state: state.get(
                "question_category", "general"
            ),  # Extracts the question_category from the current state. If no category is found, it defaults to "general"
            {
                "program_selection": "filter_parameters_extraction",  # Destination mapping
                "rules": "rules",
                "follow_up": "follow_up",
                "general": "general_question",
            },
        )

        graph.add_edge("rules", END)
        graph.add_edge("follow_up", END)
        graph.add_edge("general_question", END)
        graph.add_edge("filter_parameters_extraction", "child_parent_retriever")

        graph.add_edge("child_parent_retriever", "sg_bot")
        graph.add_edge("sg_bot", END)
        # graph.add_edge("relevant_docs_id", END)

        return graph.compile()

    def setup_run_context(self, username):
        """Setup LangSmith tracing and capture run context."""
        current_run = get_current_run_tree()
        self.current_run_id = str(current_run.id) if current_run else None

        # Add username to LangSmith trace metadata if available
        if current_run and username:
            try:
                from langsmith import update_current_run
                update_current_run(metadata={"username": username})
            except Exception as e:
                print(f"Warning: Failed to update LangSmith metadata: {e}")

        return current_run

    def prepare_initial_state(self, user_message, excluded_ids, conversation_messages):
        """Prepare initial state and instance variables for streaming."""
        # Handle conversation messages safely
        if conversation_messages:
            converted_messages = convert_db_messages_to_langchain(conversation_messages)
        else:
            converted_messages = []

        initial_state = State(
            query=user_message,
            messages=converted_messages,
            excluded_ids=excluded_ids,
        )

        # Initialize tracking variables
        self.new_excluded_ids = excluded_ids.copy() if excluded_ids else []
        self.rewritten_query = None
        self.response_type = None
        
        return initial_state

    def yield_early_metadata_if_needed(self, node_name):
        """Yield response type metadata when first chunk arrives."""
        if self.response_type is None:
            self.response_type = "programs" if node_name == "sg_bot" else "text"
            return {
                "type": "metadata",
                "response_type": self.response_type,
            }
        return None

    def extract_school_logo(self, line_buffer):
        """Extract school logo URL from buffered line content."""
        match = re.search(r"school logo\s*:\s*(https?://[^\s\n]+)", line_buffer, re.IGNORECASE)
        if match:
            school_logo_url = match.group(1)
            return {
                "type": "school_logo",
                "school_logo": school_logo_url,
            }
        return None

    def extract_program_link(self, line_buffer):
        """Extract program link URL from buffered line content."""
        match = re.search(r"program link\s*:\s*(https?://[^\s\n]+)", line_buffer, re.IGNORECASE)
        if match:
            program_link_url = match.group(1)
            return {
                "type": "program_link",
                "program_link": program_link_url,
            }
        return None

    def process_program_chunk(self, chunk_content, line_buffer, in_school_logo_line, 
                             inside_program_section, preamble_buffer, marker):
        """Process program-specific content with special handling for logos and links."""
        content_to_yield = []
        
        # Handle preamble before program section
        if not inside_program_section:
            preamble_buffer += chunk_content
            idx = preamble_buffer.find(marker)
            if idx == -1:
                content_to_yield.append(chunk_content)
            else:
                content_to_yield.append(marker + "\n")
                after_marker = preamble_buffer[idx + len(marker):]
                line_buffer += after_marker
                preamble_buffer = ""
                inside_program_section = True

        # Handle program section content
        if inside_program_section:
            line_buffer += chunk_content

            # Detect school logo lines
            if "school logo" in line_buffer.lower() and not in_school_logo_line:
                in_school_logo_line = True

            # Process complete lines
            if "\n" in line_buffer:
                if in_school_logo_line:
                    # Extract school logo
                    logo_metadata = self.extract_school_logo(line_buffer)
                    if logo_metadata:
                        content_to_yield.append(logo_metadata)
                        content_to_yield.append(json.dumps(logo_metadata) + "\n")
                    line_buffer = ""
                    in_school_logo_line = False
                
                elif "program link" in line_buffer.lower():
                    # Extract program link
                    program_metadata = self.extract_program_link(line_buffer)
                    if program_metadata:
                        content_to_yield.append(program_metadata)
                        content_to_yield.append(json.dumps(program_metadata) + "\n")
                    line_buffer = ""
                
                else:
                    # Regular program content
                    content_to_yield.append(line_buffer)
                    line_buffer = ""

        return content_to_yield, line_buffer, in_school_logo_line, inside_program_section, preamble_buffer

    def handle_chain_end_event(self, event):
        """Handle chain end events to capture state changes."""
        node_data = event["data"].get("output", {})
        if isinstance(node_data, dict):
            if "excluded_ids" in node_data:
                self.new_excluded_ids.extend(node_data["excluded_ids"])
            if "rewritten_query" in node_data:
                self.rewritten_query = node_data["rewritten_query"]

    def finalize_stream(self, content_yielded, line_buffer, in_school_logo_line):
        """Finalize stream and yield remaining content with metadata."""
        final_content = []
        
        # Flush any remaining buffer
        if line_buffer and not in_school_logo_line:
            final_content.append(line_buffer)

        # Store completion status
        self.stream_completed = content_yielded

        # Send final metadata with run_id before completion marker
        if content_yielded:
            final_metadata = {
                "type": "metadata",
                "run_id": self.current_run_id,
                "rewritten_query": self.rewritten_query,
            }
            final_content.append(final_metadata)
            final_content.append({"__stream_complete__": True})

        return final_content

    @traceable(name="Counseling-Bot")
    async def stream_workflow(
        self,
        user_message,
        excluded_ids: list = None,
        conversation_messages: Optional[List] = None,
        username: str = None,
    ):
        """
        Stream user message processing through the compiled graph.
        Only yields string content chunks - metadata is stored in instance attributes.
        Returns the run_id when streaming is complete.
        """
        try:
            # Define nodes that can stream
            STREAMING_NODES = ["general_question", "rules", "follow_up", "sg_bot"]
            
            # Setup run context and initial state
            self.setup_run_context(username)
            initial_state = self.prepare_initial_state(user_message, excluded_ids, conversation_messages)
            
            # Initialize streaming state
            content_yielded = False
            line_buffer = ""
            in_school_logo_line = False
            inside_program_section = False
            preamble_buffer = ""
            marker = "----program start----"

            # Stream events from the graph
            async for event in self.graph.astream_events(initial_state, version="v1"):
                
                # Handle streaming chunks
                if event["event"] == "on_chat_model_stream":
                    node_name = event["metadata"].get("langgraph_node")

                    if node_name in STREAMING_NODES:
                        # Yield early metadata if this is the first chunk
                        early_metadata = self.yield_early_metadata_if_needed(node_name)
                        if early_metadata:
                            yield early_metadata

                        # Process the chunk
                        chunk = event["data"]["chunk"]
                        if hasattr(chunk, "content") and chunk.content:
                            content_yielded = True
                            
                            if self.response_type == "programs":
                                # Process program content 
                                (
                                    content_to_yield,
                                    line_buffer,
                                    in_school_logo_line,
                                    inside_program_section,
                                    preamble_buffer,
                                ) = self.process_program_chunk(
                                    chunk.content,
                                    line_buffer,
                                    in_school_logo_line,
                                    inside_program_section,
                                    preamble_buffer,
                                    marker,
                                )
                                
                                # Yield all processed content
                                for content in content_to_yield:
                                    yield content
                            else:
                                # For non-program responses, stream normally
                                yield chunk.content

                # Handle chain end events for state tracking
                elif event["event"] == "on_chain_end" and event["metadata"].get("langgraph_node"):
                    self.handle_chain_end_event(event)

            # Finalize stream and yield remaining content
            final_content = self.finalize_stream(content_yielded, line_buffer, in_school_logo_line)
            for content in final_content:
                yield content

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
            "excluded_ids": self.new_excluded_ids,
            "response_type": getattr(
                self, "response_type", "text"
            ),  # added response type
        }

        print(f"DEBUG get_stream_metadata returning:")
        print(f"completed: {metadata['completed']}")
        print(f"excluded_ids: {metadata['excluded_ids']}")
        print(f"rewritten_query: {metadata['rewritten_query']}")
        print(
            f"response_type: {metadata['response_type']}"
        )  # added response type for debugging

        return metadata


bot = WorkFlow()
