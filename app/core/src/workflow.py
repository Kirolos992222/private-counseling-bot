from app.core.agents.agents import (rewrite_query_agent, 
extract_program_type_agent, 
general_question_agent,
sg_bot_agent,
question_classifier_agent,
chroma_retriever_agent,
child_parent_retriever_agent,
merger_retriever_agent,
retriever_selection_agent,
merger_retriever_id_excluder
)
from .models import *
from langgraph.graph import StateGraph, START, END
from langsmith import traceable
from langsmith.run_helpers import get_current_run_tree
from typing import Optional, List, Dict, Any
from ..agents.agents import exclude_ids
class WorkFlow:

    def __init__(self):
        self.rewrite_query_agent = rewrite_query_agent
        self.extract_program_type_agent = extract_program_type_agent
        self.general_question_agent = general_question_agent
        self.sg_bot_agent = sg_bot_agent
        self.graph = self._build_graph()
        self.current_run_id = None 
    
    def _build_graph(self):
        graph = StateGraph(State)
        
        # Add nodes
        graph.add_node("rewrite_query", self.rewrite_query_agent)
        graph.add_node("extract_program_type", self.extract_program_type_agent)
        graph.add_node("general_question", self.general_question_agent)
        graph.add_node("question_type_classifier", question_classifier_agent)
        graph.add_node("retriever_selection", retriever_selection_agent)
        graph.add_node("merger_retriever", merger_retriever_agent) 
        graph.add_node("merger_retriever_excluder", merger_retriever_id_excluder)
        graph.add_node("sg_bot", self.sg_bot_agent)
        
        # Connect nodes
        graph.add_edge(START, "rewrite_query")
        graph.add_edge("rewrite_query", "question_type_classifier")
        graph.add_conditional_edges(
        "question_type_classifier",
        lambda state: state.get("is_program_selection", False),
        {
            True: "extract_program_type",   # Continue in program selection flow
            False: "general_question"       # Invoke general LLM
        })
        graph.add_edge("general_question", END)
        graph.add_edge("extract_program_type", "retriever_selection")
        graph.add_conditional_edges(
        "retriever_selection",
        lambda state: state.get("retriever_intent", "NEW"),
        {
            "REPEAT": "merger_retriever",   # Use merger retriever for repeat queries
            "NEW": "merger_retriever_excluder"    # Use merger retriever with ID exclusion for new queries
        })
        graph.add_edge("merger_retriever", "sg_bot")
        graph.add_edge("merger_retriever_excluder", "sg_bot")
        graph.add_edge("sg_bot", END)

        return graph.compile()
    
    def run(self, query, config):
        """
        Run the workflow with the given state.
        """
        initial_state = State(query=query, exclude_ids=[]) 
        return self.graph.invoke(initial_state, config=config)
    

    @traceable
    def process_message_with_graph(
        self,
        user_message: str,
        conversation_history: Optional[List[Dict[str, Any]]] = None,
        conversation_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ):
        """
        Stream user message processing through the compiled graph.
        """
        conversation_history = conversation_history or []

        current_run = get_current_run_tree()
        self.current_run_id = str(current_run.id) if current_run else None

        initial_state = State(
            query=user_message,
            messages=conversation_history,
            conversation_id=conversation_id,
            user_id=user_id,
        )

        for chunk in self.graph.stream(initial_state):
            yield chunk

    def get_last_run_id(self):
        """
        Get the last run ID from the current run.
        """
        return self.current_run_id if self.current_run_id else None

bot = WorkFlow()