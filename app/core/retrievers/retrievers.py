from .retriever_interface import *
from .basic_vectorstore import BasicVectorstore
import json


class FilterRetriever(RetrieverInterface):
    def __init__(
        self,
        collection_name: str,
        embedding_name: str,
    ):
        """
        a vector store wrapper.

        Args:
             - collection_name, str: name of the Chroma collection
             - embedding_name, str: name of embedding model
        """
        self.collection_name = collection_name
        self.embedding_name = embedding_name
        try:
            self.vectorstore_wrapper = BasicVectorstore(collection_name, embedding_name)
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
                    search_kwargs={
                        "k": config.search_params.get("search_kwargs", {}).get("k", "")
                        or 10
                    }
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


class ChildParentRetriever(RetrieverInterface):
    def __init__(
        self,
        child_collection_name,
        embedding_name,
        parent_json_dir,
        specialization_collection_name: Optional[str] = None,
    ):
        """
        Vector store wrapper with custom logic

        Args:
            - child_collection_name, str: name of the child Chroma collection
            - embedding_name, str: name of the embedding model
            - parent_json_dir, str: directory of the parent json file
            - specialization_collection_name, str: name of the specialization Chroma collection
        """
        self.child_collection_name = child_collection_name
        self.embedding_name = embedding_name
        self.specialization_collection_name = specialization_collection_name
        self.full_retriever = FilterRetriever(
            self.child_collection_name, self.embedding_name
        )
        if self.specialization_collection_name:
            self.specialization_retriever = FilterRetriever(
                self.specialization_collection_name, self.embedding_name
            )
        else:
            self.specialization_retriever = None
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
                    rewritten_query=rewritten_query, search_params=search_params
                )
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
                    rewritten_query=rewritten_query, search_params=search_params
                )
            )

            specialization_result = None
            if self.specialization_retriever:
                specialization_result = self.specialization_retriever.invoke(
                    RetrieverConfig(
                        rewritten_query=rewritten_query, search_params=search_params
                    )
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
