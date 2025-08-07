from typing import Literal, Annotated, List, Optional, Dict
from pydantic import BaseModel, Field, field_validator
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages
from langchain_core.documents import Document

class State(TypedDict):
    query: str
    messages: Annotated[list, add_messages]
    query_type: str | None
    content: List[str] | None
    response: str | None
    rewritten_query: str | None
    program_type: List | None
    conversation_id: str 
    user_id: str
    exclude_ids: List[str]
    question_category: str | None  # Added for three-way routing
    dynamic_k: int | None  # Added for dynamic k value generation
    system_rules: str   # Added for system rules context

class QueryClassifier(BaseModel):
    is_program_selection: Literal[True, False] = Field(
        ...,
        description="binary classifier for programs"
    )

class FourWayQueryClassifier(BaseModel):
    """Four-way classifier for routing queries including follow-up"""
    question_category: Literal["program_selection", "rules", "follow_up", "general"] = Field(
        ...,
        description="Classify query into program selection, rules explanation, follow-up for missing info, or general question"
    )
    
    class Config:
        # Enable JSON serialization for LangSmith compatibility
        arbitrary_types_allowed = True
        
    def __str__(self):
        return f"FourWayQueryClassifier(question_category='{self.question_category}')"

class ProgramExtractionOutput(BaseModel):
    """structured output for program type"""
    program_type: List[
        Literal[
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
    ] = Field(default=[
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

    ], description="List of program types")

class KValueOutput(BaseModel):
    """Structured output for dynamic k value generation"""
    k_value: int = Field(
        ..., 
        ge=1, 
        le=50, 
        description="Number of documents to retrieve (between 1 and 50)"
    )
    reasoning: str = Field(
        ..., 
        description="Brief explanation for the chosen k value"
    )
    
class RetrieverConfig(BaseModel):
    """Configuration for document retriever"""
    embeddings_name: str = "intfloat/e5-large-v2"
    persist_directory: str = "data/vector_store/nd_intfloat_e5_large"
    k: int = 12
    apply_filter: bool = True
    filter_keyword: Optional[str] = None
    grande_ecole_persist_directory: str = "data/databases/grande_ecole_db"
    specialized_schools_persist_directory: str = "data/databases/specialized_schools_db"
