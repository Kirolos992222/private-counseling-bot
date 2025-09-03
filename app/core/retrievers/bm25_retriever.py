from langchain_chroma import Chroma
from langchain_community.retrievers import BM25Retriever
from langchain_huggingface import HuggingFaceEmbeddings
from langchain.schema import Document


def create_bm25_retriever(vectorstore_directory, embeddings_name):
    """create bm25 from already created vector database"""
    embedding_function = HuggingFaceEmbeddings(model_name=embeddings_name)
    vectorstore = Chroma(
        persist_directory=vectorstore_directory, embedding_function=embedding_function
    )
    docs = vectorstore.get()["documents"]
    documents = [Document(page_content=doc, metadata={}) for doc in docs]
    bm25_retriever = BM25Retriever.from_documents(documents=documents)
    bm25_retriever.k = 10
    return bm25_retriever
