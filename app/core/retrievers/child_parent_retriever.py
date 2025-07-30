from app.core.retrievers.child_parent_splitter import ChildParentSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from functools import lru_cache
from app.core.src.models import RetrieverConfig, State

# Caches for embeddings models and vectorstores
_EMBEDDINGS_CACHE = {}
_VECTORSTORE_CACHE = {}

chroma_documents_path = "/Users/beshoy/miniconda3/counselling-bot/data/processed/grande_ecole.json"
heading = "## 📅 Detailed Program Information" 

@lru_cache(maxsize=5)  # Cache the last 5 embedding model configurations
def get_embeddings(model_name: str):
    """Get embeddings model, using cache if available."""
    if model_name not in _EMBEDDINGS_CACHE:
        print(f"Loading embeddings model: {model_name}")
        _EMBEDDINGS_CACHE[model_name] = HuggingFaceEmbeddings(model_name=model_name)
    return _EMBEDDINGS_CACHE[model_name]

def get_vectorstore(persist_directory: str, embedding_function):
    """Get vectorstore, using cache if available."""
    cache_key = f"{persist_directory}_{id(embedding_function)}"
    if cache_key not in _VECTORSTORE_CACHE:
        splitter = ChildParentSplitter(chroma_documents_path, heading)
        splitter.create_child_vectorstore()
        print(f"Loading vectorstore from: {persist_directory}")
        splitter.save_parent_documents("data/parent_documents.json")
        _VECTORSTORE_CACHE[cache_key] = splitter.create_vectorstore()    
    return _VECTORSTORE_CACHE[cache_key]


def create_child_retriever(state: State):
    """
    Create a retriever that splits documents into parent and child documents based on a specified heading.
    """
    config = RetrieverConfig()
    filter_keyword = state.get("program_type")
    print(filter_keyword)
    k = config.k 
    embeddings = get_embeddings(config.embeddings_name)
    vectorstore = get_vectorstore(config.persist_directory, embeddings)

    if config.apply_filter:
        # Case 1: Use filter_keyword if provided
        if filter_keyword:
            retriever = vectorstore.as_retriever(
                search_type="mmr",
                search_kwargs={
                    "k": k if k else 5,
                    "filter": {"program_type": {"$in": filter_keyword}},
                    "lambda_mult": 0.7,
                },
            )
        # Case 2: No filter criteria but apply_filter is True
        else:
            retriever = vectorstore.as_retriever(
                search_kwargs={
                    "filter": {
                        "program_type": {
                            "$in": [
                                "less selective master",
                                "Mastère Spécialisé®",
                                "MSc",
                                "BBA",
                                "Other",
                                "Bachelor",
                                "MBA",
                                "Cycle Préparatoire",
                                "BTS",
                            ]
                        }
                    },
                    "k": k if k else 5,
                }
            )
    # Case 3: No filtering at all
    else:
        retriever = vectorstore.as_retriever(
            search_kwargs={"filter": {"program_type": {"$eq": ""}}, "k": k if k else 10}
        )
    return retriever



def create_grande_ecole_retriever(state: State):
    """
    Create a retriever for Grande Ecole documents.
    """
    config = RetrieverConfig()
    embeddings = get_embeddings(config.embeddings_name)
    vectorstore = get_vectorstore(config.grande_ecole_persist_directory, embeddings)
    filter_keyword = state.get("program_type")
    if config.apply_filter:
        # Case 1: Use filter_keyword if provided
        if filter_keyword:
            retriever = vectorstore.as_retriever(
                search_type="mmr",
                search_kwargs={
                    "k": config.k if config.k else 5,
                    "filter": {"program_type": {"$in": filter_keyword}},
                    "lambda_mult": 0.7,
                },
            )
        # Case 2: No filter criteria but apply_filter is True
        else:
            retriever = vectorstore.as_retriever(
                search_kwargs={
                    "filter": {
                        "program_type": {
                            "$in": [
                                "less selective master",
                                "Mastère Spécialisé®",
                                "MSc",
                                "BBA",
                                "Other",
                                "Bachelor",
                                "MBA",
                                "Cycle Préparatoire",
                                "BTS",
                            ]
                        }
                    },
                    "k": config.k if config.k else 5,
                }
            )
    # Case 3: No filtering at all
    else:
        retriever = vectorstore.as_retriever(
            search_kwargs={"filter": {"program_type": {"$eq": ""}}, "k": config.k if config.k else 10}
        )
    return retriever
def create_vectorstore_as_retriever():
    """
    Create a vectorstore as a retriever.
    """
    config = RetrieverConfig()
    embeddings = get_embeddings(config.embeddings_name)
    vectorstore = get_vectorstore(config.specialized_schools_persist_directory, embeddings)
    
    retriever = vectorstore.as_retriever(
        search_kwargs={"k": config.k if config.k else 10}
    )
    return retriever
