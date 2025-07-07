from typing import Literal, Annotated, List, Optional, Dict
from pydantic import BaseModel, Field
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages
from langchain_core.documents import Document

class State(TypedDict):
    query: str
    messages: Annotated[list, add_messages]
    query_type: str | None
    content: List[Document] | None
    response: str | None
    

class QueryClassifier(BaseModel):
    query_type: Literal["general_question", "program_selection"] = Field(
        ...,
        description="Classify if the query is a general question or program selection."
    )

class ProgramExtractionOutput(BaseModel):
    """structured output for program type"""
    program_type: List[
        Literal[
            "Mastère Spécialisé",
            "Master",
            "MSc",
            "less selective master",
            "MBA",
            "MSc level under MBA label",
            "BTS"
        ]
    ]
    
class RetrieverConfig(BaseModel):
    """Configuration for document retriever"""
    embeddings_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    persist_directory: str = "./chroma_db"
    k: int = 10
    apply_filter: bool = False
    filter_keyword: Optional[str] = None
