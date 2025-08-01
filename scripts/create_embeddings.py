import json
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents import Document
from typing import Optional
from pydantic import BaseModel

with open('data/processed/chroma_documents_json.json', 'r', encoding='utf-8') as f:
    chroma_docs = json.load(f)

class RetrieverConfig(BaseModel):
    """Configuration for document retriever"""
    embeddings_name: str = "intfloat/e5-large-v2"
    persist_directory: str = "data/vector_store/secondcup_intfloat_e5_large_json"
    k: int = 10
    apply_filter: bool = True
    filter_keyword: Optional[str] = None

config = RetrieverConfig()
model_name = config.embeddings_name
model_kwargs = {'device': 'cpu'}
encode_kwargs = {'normalize_embeddings': False}

embeddings = HuggingFaceEmbeddings(
    model_name=model_name,
    model_kwargs=model_kwargs,
    encode_kwargs=encode_kwargs
)

vector_store = Chroma(
    embedding_function=embeddings,
    persist_directory=config.persist_directory,  # Where to save data locally, remove if not necessary
)

documents = [Document(page_content=doc['page_content'],
                    metadata=doc['metadata']) for doc in chroma_docs]

vector_store.add_documents(documents=documents)

