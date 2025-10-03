from typing import Literal, Annotated, List
from pydantic import BaseModel, Field
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages


class State(TypedDict):
    query: str
    messages: Annotated[list, add_messages]
    query_type: str | None
    content: List[str] | None
    response: str | None
    rewritten_query: str | None
    program_type: List | None
    excluded_ids: List[str]
    question_category: str | None
    dynamic_k: int | None
    retriever_intent: str | None
    primo_arrivant: str | None


class QueryClassifier(BaseModel):
    is_program_selection: Literal[True, False] = Field(
        ..., description="binary classifier for programs"
    )


class FiveWayQueryClassifier(BaseModel):
    question_category: Literal[
        "program_selection", "rules", "follow_up", "general", "primo_arrivant"
    ] = Field(
        ...,
        description="Classify query into program selection, rules explanation, follow-up for missing info, general question or primo_arrivant",
    )

    class Config:
        arbitrary_types_allowed = True
        extra = "forbid"

    def __reduce__(self):
        return (self.__class__, (self.question_category,))

    def dict(self, **kwargs):
        return {"question_category": self.question_category}


class ProgramExtractionOutput(BaseModel):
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
    ] = Field(
        default=[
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
        ],
        description="List of program types",
    )


class KValueOutput(BaseModel):
    k_value: int = Field(
        ...,
        ge=1,
        le=50,
        description="Number of documents to retrieve (between 1 and 50)",
    )
    reasoning: str = Field(..., description="Brief explanation for the chosen k value")


class RetrieverIntentOutput(BaseModel):
    retriever_intent: Literal["REPEAT", "NEW"] = Field(
        ..., description="Intent for the retriever: REPEAT or NEW"
    )
