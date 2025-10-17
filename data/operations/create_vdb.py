import json
from collections import defaultdict
from langchain_core.documents import Document

# from app.core.src.models import RetrieverConfig
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
import os

chroma_documents_path = "chroma_documents/chroma_documents_programs.json"
specialization_path = "chroma_documents/chroma_documents_specializations.json"


def convert_to_documents(documents_list):
    """Convert dicts to LangChain Document objects."""
    documents = []
    for doc in documents_list:
        document = Document(
            page_content=json.dumps(doc.get("page_content", {}), ensure_ascii=False),
            metadata=doc.get("metadata", {}),
        )
        documents.append(document)
    return documents


def create_vectorstore(persist_directory):
    model_name = "intfloat/e5-large"
    model_kwargs = {"device": "cpu"}
    encode_kwargs = {"normalize_embeddings": False}

    # Load program documents
    with open(chroma_documents_path, "r", encoding="utf-8") as f:
        programs_raw = json.load(f)

    # Load specialization documents
    with open(specialization_path, "r", encoding="utf-8") as f:
        specializations_raw = json.load(f)

    # Convert to Document objects
    programs_documents = convert_to_documents(programs_raw)
    specializations_documents = convert_to_documents(specializations_raw)

    embeddings = HuggingFaceEmbeddings(
        model_name=model_name,
        model_kwargs=model_kwargs,
        encode_kwargs=encode_kwargs,
    )
    print(f"embeddings loaded: {embeddings}")

    programs_collection = Chroma(
        collection_name="program_selection",
        embedding_function=embeddings,
        persist_directory=persist_directory,
    )

    specializations_collection = Chroma(
        collection_name="specialization",
        embedding_function=embeddings,
        persist_directory=persist_directory,
    )

    # Add documents if collections are empty
    if len(programs_collection.get()["ids"]) == 0:
        print(
            f"adding {len(programs_documents)} program documents to programs collection"
        )
        programs_collection.add_documents(documents=programs_documents)
        print(f"program documents added to programs collection")

    if len(specializations_collection.get()["ids"]) == 0:
        print(
            f"adding {len(specializations_documents)} specialization documents to specializations collection"
        )
        specializations_collection.add_documents(documents=specializations_documents)
        print(f"specialization documents added to specializations collection")

    return programs_collection, specializations_collection


if __name__ == "__main__":
    print("CREATING VECTOR STORES")

    programs_coll, spec_coll = create_vectorstore(
        persist_directory="data/vector_store/combined_collections"
    )

    print(f"\nProgram documents indexed: {len(programs_coll.get()['ids'])}")
    print(f"Specialization documents indexed: {len(spec_coll.get()['ids'])}")
    print("Vector stores created successfully!")
