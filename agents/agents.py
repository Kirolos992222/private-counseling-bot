from src.models import State, QueryClassifier, ProgramExtractionOutput
from src.prompts import *

def rewrite_query(state: State) -> str:
    """
    Rewrite the query in the state based on the query type.
    """
    user_query = state.get("query", "")
    chat_history = state.get("messages", [])

    messages = []
