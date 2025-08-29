from abc import ABC
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
import logging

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
        max_retries = 3
        for attempt in range(max_retries):
            try:
                vectorstore = Chroma(persist_directory=self.directory, embedding_function=self.embedding_function)
                # Test the vectorstore by trying to get its collection
                try:
                    collection = vectorstore._collection
                    if collection is not None:
                        return vectorstore
                except Exception:
                    pass
                return vectorstore
            except Exception as e:
                # Handle MessageFactory and other ChromaDB compatibility issues
                error_msg = str(e)
                if "MessageFactory" in error_msg or "GetPrototype" in error_msg:
                    logging.warning(f"ChromaDB compatibility issue on attempt {attempt + 1}: {e}")
                    if attempt < max_retries - 1:
                        logging.warning("Retrying vectorstore creation...")
                        continue
                    else:
                        logging.error("Failed to create vectorstore after all retries")
                        return None
                else:
                    logging.error(f"Unexpected vectorstore error: {e}")
                    if attempt < max_retries - 1:
                        continue
                    else:
                        raise e
        
        logging.error("Failed to create vectorstore after all attempts")
        return None