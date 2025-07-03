from langchain_chroma import Chroma 
from langchain_huggingface import HuggingFaceEmbeddings
from typing import Optional


EMBEDDINGS_NAME = ""
PERSIST_DIRECTORY = ""
K = 10

def clean_program_types():
    pass


def create_retriever(
    embeddings_name,
    persist_directory,
    k: int,
    apply_filter: bool = False,
    filter_keyword: Optional[str] = None,
    filter_criteria: Optional[dict] = None,
):
    """
    Function to create retriever with filter criteria.
    ARGS:
        embeddings_name (str): The name of the embeddings model to use.
        persist_directory (str): The directory where the vector database is located.
        k (int): The number of results to return (default is SIMILARITY_K).
        apply_filter (bool): Whether to apply a filter to the retriever.
        filter_keyword (optional): Optional keyword to filter the retriever by.
        filter_criteria (optional): Optional criteria for filtering the retriever.
    RETURNS:
        retreiver: A retriever instance configured with the specified parameters.
    """
    embeddings = HuggingFaceEmbeddings(model_name=embeddings_name)
    vectorstore = Chroma(persist_directory=persist_directory,embedding_function=embeddings)    
    if apply_filter:
        # Case 1: Use new filter_criteria if provided
        if filter_criteria:
            retreiver = vectorstore.as_retriever(
                search_type="mmr",
                search_kwargs={
                    "k": k if k else 5,
                    "filter": filter_criteria,
                    "lambda_mult": 0.7,
                },
            )
        # Case 2: Backward compatibility with filter_keyword
        elif filter_keyword:
            retreiver = vectorstore.as_retriever(
                search_type="mmr",
                search_kwargs={
                    "filter": {"program_type": {"$in": filter_keyword}},
                    "k": k if k else 5,
                    "lambda_mult": 0.7,
                },
            )
        # Case 3: No filter criteria but apply_filter is True
        else:
            retreiver = vectorstore.as_retriever(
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
    # Case 4: No filtering at al
    # will be used when vdb is duplicated with no metadata
    else:
        retreiver = vectorstore.as_retriever(
            search_kwargs={"filter": {"program_type": {"$eq": ""}}, "k": k if k else 10}
        )

    return retreiver

cleaned_program_types = clean_program_types()
retriever = create_retriever(EMBEDDINGS_NAME,PERSIST_DIRECTORY,K,apply_filter=True,filter_keyword=cleaned_program_types)
