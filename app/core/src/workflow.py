from app.core.agents.agents import (rewrite_query_agent, 
extract_program_type_agent, 
general_question_agent,
sg_bot_agent,
question_classifier_agent,
chroma_retriever_agent
)
from .models import *
from langgraph.graph import StateGraph, START, END
from langsmith import traceable
from typing import Optional, List, Dict, Any

class WorkFlow:

    def __init__(self):
        self.rewrite_query_agent = rewrite_query_agent
        self.extract_program_type_agent = extract_program_type_agent
        self.general_question_agent = general_question_agent
        self.sg_bot_agent = sg_bot_agent
        self.graph = self._build_graph()
    
    def _build_graph(self):
        graph = StateGraph(State)
        
        # Add nodes
        graph.add_node("rewrite_query", self.rewrite_query_agent)
        graph.add_node("extract_program_type", self.extract_program_type_agent)
        graph.add_node("general_question", self.general_question_agent)
        graph.add_node("question_type_classifier", question_classifier_agent)
        graph.add_node("retriever", chroma_retriever_agent)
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
        graph.add_edge("extract_program_type", "retriever")
        graph.add_edge("retriever", "sg_bot")
        graph.add_edge("sg_bot", END)

        return graph.compile()
    
    def run(self, query, config):
        """
        Run the workflow with the given state.
        """
        initial_state = State(query=query) 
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

        initial_state = State(
            query=user_message,
            messages=conversation_history,
            conversation_id=conversation_id,
            user_id=user_id
        )

        # Try to capture the current LangSmith run ID
        langsmith_run_id = None
        try:
            from langsmith import get_current_run_tree
            run_tree = get_current_run_tree()
            if run_tree and run_tree.id:
                langsmith_run_id = str(run_tree.id)
                print(f"📊 Workflow captured LangSmith run ID: {langsmith_run_id}")
        except Exception as e:
            print(f"⚠️ Could not capture LangSmith run ID in workflow: {e}")

        for chunk in self.graph.stream(initial_state):
            # Add the langsmith_run_id to each chunk if available
            if isinstance(chunk, dict) and langsmith_run_id:
                for key in chunk:
                    if isinstance(chunk[key], dict):
                        chunk[key]["langsmith_run_id"] = langsmith_run_id
            yield chunk

bot = WorkFlow()