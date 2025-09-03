from app.core.retrievers.bm25_retriever import create_bm25_retriever
from app.core.retrievers.chroma_retriever import create_retriever
from langchain.retrievers import EnsembleRetriever
from app.core.src.models import RetrieverConfig, State


def create_ensemble_retriever(state: State):
    config = RetrieverConfig()
    bm_25_retriever = create_bm25_retriever(
        config.persist_directory, config.embeddings_name
    )
    chroma_retriever = create_retriever(state=state)
    ensemble_retriever = EnsembleRetriever(
        retrievers=[bm_25_retriever, chroma_retriever], weights=[0.4, 0.6]
    )
    return ensemble_retriever
