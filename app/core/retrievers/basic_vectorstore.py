from abc import ABC
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

class BasicVectorstore(ABC):
    _embedding_cache = {}

    def __init__(self, directory: str, embedding_name: str):
        self.directory = directory
        self.embedding_name = embedding_name
        self.embedding_function = self._get_embeddings()
        self.vectorstore = self.get_vectorstore()

    def _get_embeddings(self):
        if self.embedding_name not in self._embedding_cache:
            self._embedding_cache[self.embedding_name] = HuggingFaceEmbeddings(model_name=self.embedding_name)
        return self._embedding_cache[self.embedding_name]

    def get_vectorstore(self):
        return Chroma(persist_directory=self.directory, embedding_function=self.embedding_function)