from .retriever_interface import *
from .basic_vectorstore import BasicVectorstore
from langchain_community.retrievers import BM25Retriever
from langchain.retrievers import EnsembleRetriever
import json


class BasicRetriever(RetrieverInterface):
    def __init__(self, directory: str, embedding_name: str):
        """
        a basic vector store wrapper with no custom logic.

        Args:
             - director, str: vector store directory
             - embedding_name, str: name of embedding model
        """
        self.directory = directory
        self.embedding_name = embedding_name
        # ✅ Get the actual Chroma vectorstore, not the wrapper
        vectorstore_wrapper = BasicVectorstore(self.directory, self.embedding_name)
        self.vectorstore = vectorstore_wrapper.get_vectorstore()

    def invoke(self, config: RetrieverConfig):
        """
        retrieve documents from the retriever

        Args:
            - config, RetrieverConfig: holds the args for the retriever

        Returns:
            - {'content': result}, result is the output of the retriever
        """
        search_params = config.search_params
        rewritten_query = config.rewritten_query

        retriever = self.vectorstore.as_retriever(**search_params)
        results = retriever.invoke(rewritten_query)
        return {"content": results}

    def multiple_invoke(self, config: RetrieverConfig):
        pass


class FilterRetriever(RetrieverInterface):
    def __init__(
        self,
        directory: str,
        embedding_name: str,
    ):
        """
        a vector store wrapper.

        Args:
             - director, str: vector store directory
             - embedding_name, str: name of embedding model
        """
        self.directory = directory
        self.embedding_name = embedding_name
        try:
            self.vectorstore_wrapper = BasicVectorstore(directory, embedding_name)
            self.vectorstore = (
                self.vectorstore_wrapper.get_vectorstore()
            )  # ✅ Get the actual Chroma vectorstore
        except Exception as e:
            print(f"⚠️ Warning: Failed to initialize vectorstore: {e}")
            self.vectorstore_wrapper = None
            self.vectorstore = None

    # ✅ Rest of the methods remain the same...
    def invoke(self, config: RetrieverConfig):
        """
        returns documents from retriever

        Args:
            - config, RetrieverConfig: holds the args for the retriever

        Returns:
            - {'content': result}, result is the output of the retriever
        """
        search_params = config.search_params
        rewritten_query = config.rewritten_query

        try:
            # get all keyword args from config and pass to retriever
            retriever = self.vectorstore.as_retriever(**search_params)

        except Exception as e:
            print(f"⚠️ Warning: Failed to create retriever: {e}")
            # Fallback to basic retriever without filters
            try:
                retriever = self.vectorstore.as_retriever(
                    search_kwargs={"k": config.search_params.get("search_kwargs", {}).get("k", "")
                                        or 10}
                )
            except Exception as e2:
                print(f"⚠️ Warning: Failed to create basic retriever: {e2}")
                retriever = None

        if self.vectorstore is None or retriever is None:
            print("⚠️ Warning: Retriever not available, returning empty results")
            return {"content": []}

        try:
            results = retriever.invoke(rewritten_query)
            return {"content": results}
        except Exception as e:
            print(f"⚠️ Warning: Retrieval failed: {e}")
            return {"content": []}

    def multiple_invoke(self, config: RetrieverConfig):
        pass


class BM25RetrieverWrapper(RetrieverInterface):
    def __init__(self, documents_list):
        self.retriever = self._create(documents_list)

    def _create(self, documents_list):
        return BM25Retriever.from_documents(documents=documents_list)

    def invoke(self, rewritten_query):
        pass

    def multiple_invoke(
        self, rewritten_query: str, parent_json_directory: Optional[str]
    ):
        pass


class EnsembleRetrieverWrapper(RetrieverInterface):
    def __init__(self, retriever_list: list, weights: list):
        self.retriever = self._create(retriever_list, weights)

    def _create(self, retriever_list: list, weights: list):
        self.retriever = EnsembleRetriever(retrievers=retriever_list, weights=weights)
        return self.retriever

    def invoke(self, rewritten_query: str):
        results = self.retriever.invoke(rewritten_query)
        return {"content": results}

    def multiple_invoke(
        self, rewritten_query: str, parent_json_directory: Optional[str]
    ):
        pass


class ChildParentRetriever(RetrieverInterface):
    def __init__(
        self,
        child_directory,
        embedding_name,
        parent_json_dir,
        specialization_directory: Optional[str] = None,
    ):
        """
        Vector store wrapper with custom logic

        Args:
            - child_directory, str: directory of the vector store
            - embedding_name, str: name of the embedding model
            - parent_json_dir, str: directory of the parent json file
            - specialization_directory, str: directory of the specialization directory
        """
        self.child_directory = child_directory
        self.embedding_name = embedding_name
        self.specialization_directory = specialization_directory
        self.full_retriever = FilterRetriever(self.child_directory,
                                              self.embedding_name)
        self.specialization_retriever = FilterRetriever(self.specialization_directory,
                                                        self.embedding_name)
        self.parent_json_directory = parent_json_dir

    def invoke(self, config: RetrieverConfig):
        """
        Args:
            - config, RetrieverConfig: holds the args for the retriever

        Returns:
            - {'content': result}, result is the output of the retriever
        """
        rewritten_query = config.rewritten_query
        search_params = config.search_params

        try:
            children_result = self.full_retriever.invoke(
                RetrieverConfig(
                    rewritten_query=rewritten_query,
                    search_params=search_params)
            )

            # Extract content from the result
            children_docs = (
                children_result.get("content", []) if children_result else []
            )

            with open(self.parent_json_directory, "r") as f:
                parent_data = json.load(f)

            ids = []
            # Extract IDs from Document objects
            for doc in children_docs:
                if hasattr(doc, "metadata") and "id" in doc.metadata:
                    ids.append(doc.metadata["id"])
                elif isinstance(doc, dict) and "id" in doc:
                    ids.append(doc["id"])

            results = []
            for doc_id, document in parent_data.items():
                if doc_id in ids:
                    results.append(document)

            return {"content": results}

        except Exception as e:
            print(f"⚠️ Warning: ChildParentRetriever invoke failed: {e}")
            return {"content": []}

    def multiple_invoke(self, config: RetrieverConfig):
        """
        Args:
             - config, RetrieverConfig: holds the args for the retriever: rewritten query, search type, and search kwargs

        Returns:
            - {'content': result}, result is the output of the retriever
        """
        rewritten_query = config.rewritten_query
        search_params = config.search_params

        try:
            children_result = self.full_retriever.invoke(
                RetrieverConfig(
                    rewritten_query=rewritten_query,
                    search_params=search_params)
            )

            specialization_result = self.specialization_retriever.invoke(
                RetrieverConfig(
                    rewritten_query=rewritten_query,
                    search_params=search_params)
            )

            # Extract content from the results
            children_docs = (
                children_result.get("content", []) if children_result else []
            )
            specialization_docs = (
                specialization_result.get("content", [])
                if specialization_result
                else []
            )

            with open(self.parent_json_directory, "r") as f:
                parent_docs = json.load(f)

            ids = []
            # Extract IDs from Document objects
            for doc in children_docs:
                if hasattr(doc, "metadata") and "id" in doc.metadata:
                    ids.append(doc.metadata["id"])
                elif isinstance(doc, dict) and "id" in doc:
                    ids.append(doc["id"])

            for doc in specialization_docs:
                if hasattr(doc, "metadata") and "id" in doc.metadata:
                    ids.append(doc.metadata["id"])
                elif isinstance(doc, dict) and "id" in doc:
                    ids.append(doc["id"])

            results = []
            for doc_id, document in parent_docs.items():
                if doc_id in set(ids):
                    results.append(document)

            return {"content": results}

        except Exception as e:
            print(f"⚠️ Warning: ChildParentRetriever multiple_invoke failed: {e}")
            return {"content": []}