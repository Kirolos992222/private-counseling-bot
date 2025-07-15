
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
    rewritten_query: str | None
    program_type: List | None
    conversation_id: str 
    user_id: str

class QueryClassifier(BaseModel):
    is_program_selection: Literal[True, False] = Field(
        ...,
        description="binary classifier for programs"
    )

class ProgramExtractionOutput(BaseModel):
    """structured output for program type"""
    program_type: List[
        Literal[
            "Mastère Spécialisé®",
            "Master",
            "MSc",
            "less selective master",
            "MBA",
            "MSc level under MBA label",
            "BTS",
            "Bachelor"
        ]
    ]
    
class RetrieverConfig(BaseModel):
    """Configuration for document retriever"""
    embeddings_name: str = "intfloat/multilingual-e5-large-instruct"
    persist_directory: str = "/Users/mohamed-orabi/work/counselling-bot/chroma_langchain_db"
    k: int = 10
    apply_filter: bool = True
    filter_keyword: Optional[str] = None
