from app.core.retrievers.child_parent_splitter import ChildParentSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from functools import lru_cache
from app.core.src.models import RetrieverConfig, State

# Caches for embeddings models and vectorstores
_EMBEDDINGS_CACHE = {}
_VECTORSTORE_CACHE = {}

heading = "## 📅 Detailed Program Information" 

@lru_cache(maxsize=5)  # Cache the last 5 embedding model configurations
def get_embeddings(model_name: str):
    """Get embeddings model, using cache if available."""
    if model_name not in _EMBEDDINGS_CACHE:
        print(f"Loading embeddings model: {model_name}")
        _EMBEDDINGS_CACHE[model_name] = HuggingFaceEmbeddings(model_name=model_name)
    return _EMBEDDINGS_CACHE[model_name]

def get_vectorstore(chroma_documents_path, persist_directory: str, embedding_function):
    """Get vectorstore, using cache if available."""
    cache_key = f"{persist_directory}_{id(embedding_function)}"
    if cache_key not in _VECTORSTORE_CACHE:
        splitter = ChildParentSplitter(chroma_documents_path, heading)
        splitter.create_child_vectorstore()
        print(f"Loading vectorstore from: {persist_directory}")
        # splitter.save_parent_documents("data/parent_documents.json")
        _VECTORSTORE_CACHE[cache_key] = splitter.create_vectorstore(persist_directory)    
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
    return retriever

def create_grande_ecole_retriever(state: State, excluder: bool = False, exclude_ids: list = None):
    """
    Create a retriever for Grande Ecole documents.
    """
    config = RetrieverConfig()
    embeddings = get_embeddings(config.embeddings_name)
    vectorstore = get_vectorstore('data/processed/grande_ecole.json', config.grande_ecole_persist_directory, embeddings)
    filter_keyword = state.get("program_type")
    if filter_keyword and not excluder:
        retriever = vectorstore.as_retriever(
            search_type="mmr",
            search_kwargs={
                "k": config.k if config.k else 10,
                "filter": {"program_type": {"$in": filter_keyword}},
                "lambda_mult": 0.8,
            },
        )
    else:     
        filter_conditions = []
        print(f'exclude_ids: {exclude_ids}')
        
        if exclude_ids:
            filter_conditions.append({"id": {"$nin": exclude_ids}})
            print(f"Filter conditions after excluding IDs: {filter_conditions}")

        if filter_keyword:
            filter_conditions.append({"program_type": {"$in": filter_keyword}})

        # Only apply filter if there are actual filter criteria
        if filter_conditions:
            # If multiple conditions, use $and operator for ChromaDB
            if len(filter_conditions) > 1:
                filters = {"$and": filter_conditions}
            else:
                filters = filter_conditions[0]
                
            retriever = vectorstore.as_retriever(
                search_type="mmr",
                search_kwargs={
                    "k": config.k if config.k else 10,
                    "filter": filters,
                    "lambda_mult": 0.8,
                },
            )
        else:
            # No filters to apply, use basic retriever
            retriever = vectorstore.as_retriever(
                search_type="mmr",
                search_kwargs={
                    "k": config.k if config.k else 10,
                    "lambda_mult": 0.8,
                },
            )
    return retriever

def create_unfiltered_retriever(excluder: bool = False, exclude_ids: list = None):
    """
    Create a vectorstore as a retriever.
    """
    config = RetrieverConfig()
    embeddings = get_embeddings(config.embeddings_name)
    vectorstore = get_vectorstore('data/processed/specialized_schools.json', config.specialized_schools_persist_directory, embeddings)

    if excluder and exclude_ids:
        retriever = vectorstore.as_retriever(
            search_type="mmr",
            search_kwargs={
                "k": config.k if config.k else 10,
                "filter": {"id": {"$nin": exclude_ids}},
                "lambda_mult": 0.8,
            },
        )
    else:
        retriever = vectorstore.as_retriever(
            search_kwargs={"k": 10}
        )
    return retriever

def create_filtered_retriever(state: State, exclude_ids: list = None):
    """
    Create a retriever that excludes specific document IDs.
    
    Args:
        state: The current state containing program_type and other filters
        exclude_ids: List of document IDs to exclude from results
    
    Returns:
        A retriever that filters out the specified document IDs
    """
    config = RetrieverConfig()
    filter_keyword = state.get("program_type")
    k = config.k 
    embeddings = get_embeddings(config.embeddings_name)
    vectorstore = get_vectorstore(config.persist_directory, embeddings)
    
    # Build filter criteria
    filter_conditions = []
    
    # Add program type filter if available
    if filter_keyword:
        filter_conditions.append({"program_type": {"$in": filter_keyword}})
    
    # Add exclude IDs filter if provided
    if exclude_ids:
        filter_conditions.append({"id": {"$nin": exclude_ids}})
    
    # Create retriever with combined filters
    if filter_conditions:
        # If multiple conditions, use $and operator for ChromaDB
        if len(filter_conditions) > 1:
            filter_criteria = {"$and": filter_conditions}
        else:
            filter_criteria = filter_conditions[0]
            
        retriever = vectorstore.as_retriever(
            search_type="mmr",
            search_kwargs={
                "k": k if k else 10,
                "filter": filter_criteria,
                "lambda_mult": 0.7,
            },
        )
    else:
        # No filters, use basic retriever
        retriever = vectorstore.as_retriever(
            search_type="mmr", 
            search_kwargs={
                "k": k if k else 10,
                "lambda_mult": 0.7,
            }
        )
    
    return retriever

