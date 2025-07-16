from agents.agents import (rewrite_query_agent, 
extract_program_type_agent, 
general_question_agent,
sg_bot_agent,
question_classifier_agent,
chroma_retriever_agent, 
ensemble_retriever_agent
)
from .models import *
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from typing import Optional, List, Dict, Any

class WorkFlow:

    def __init__(self):
        self.rewrite_query_agent = rewrite_query_agent
        self.extract_program_type_agent = extract_program_type_agent
        self.general_question_agent = general_question_agent
        self.sg_bot_agent = sg_bot_agent
    
    def _build_graph(self):
        graph = StateGraph(State)
        
        # Add nodes
        graph.add_node("rewrite_query", self.rewrite_query_agent)
        graph.add_node("extract_program_type", self.extract_program_type_agent)
        graph.add_node("general_question", self.general_question_agent)
        graph.add_node("question_type_classifier", question_classifier_agent)
        graph.add_node("retriever", ensemble_retriever_agent)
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

        memory = MemorySaver()
        return graph.compile(checkpointer=memory)
    
    def run(self, query):
        """
        Run the workflow with the given state.
        """
        initial_state = State(query=query) 
        graph = self._build_graph()
        return graph.invoke(initial_state)
    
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

        # Convert chat history to the format LangGraph expects
        messages = [
            {
                "type": "human" if item["role"] == "user" else "ai",
                "content": item["content"],
            }
            for item in conversation_history
        ]
        messages.append({"type": "human", "content": user_message})

        initial_state = {
            "query": user_message,
            "messages": messages,
            "query_type": None,
            "content": None,
            "response": None,
            "conversation_id": conversation_id,
            "user_id": user_id,
        }

    #     class State(TypedDict):
    # query: str
    # messages: Annotated[list, add_messages]
    # query_type: str | None
    # content: List[Document] | None
    # response: str | None
    # rewritten_query: str | None
        
        graph = self._build_graph()
        
        # Stream the graph execution
        for chunk in graph.stream(initial_state):
            yield chunk
    
