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
        self.filter_keyword = None
        self.k_value = None
        self.retriever = self._create()

    def _create(self):
        if self.vectorstore is None:
            print("⚠️ Warning: Vectorstore is None, retriever will return empty results")
            return self

        try:
            if self.filter_keyword:
                # ✅ Use the actual Chroma vectorstore (not the wrapper)
                self.retriever = self.vectorstore.as_retriever(
                    search_type="mmr",
                    search_kwargs={
                        "k": self.k_value,
                        "where": {"program_type": {"$in": self.filter_keyword}},
                        "lambda_mult": 0.7,
                    },
                )
            else:
                # ✅ Use the actual Chroma vectorstore (not the wrapper)
                self.retriever = self.vectorstore.as_retriever(
                    search_kwargs={
                        "k": self.k_value,
                        "where": {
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
                    }
                )
        except Exception as e:
            print(f"⚠️ Warning: Failed to create retriever: {e}")
            # Fallback to basic retriever without filters
            try:
                self.retriever = self.vectorstore.as_retriever(
                    search_kwargs={"k": self.k_value or 10}
                )
            except Exception as e2:
                print(f"⚠️ Warning: Failed to create basic retriever: {e2}")
                self.retriever = None

        return self

    # ✅ Rest of the methods remain the same...
    def invoke(self, rewritten_query, filter_keyword, k_value):
        self.filter_keyword = filter_keyword
        self.k_value = k_value
        self._create()

        if self.vectorstore is None or self.retriever is None:
            print("⚠️ Warning: Retriever not available, returning empty results")
            return {"content": []}

        try:
            results = self.retriever.invoke(rewritten_query)
            return {"content": results}
        except Exception as e:
            print(f"⚠️ Warning: Retrieval failed: {e}")
            return {"content": []}

    def multiple_invoke(
        self, rewritten_query: str, parent_json_directory: Optional[str]
    ):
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


class ChildParentRetriever(RetrieverInterface, Excluding):
    def __init__(
        self,
        child_directory,
        embedding_name,
        specialization_directory: Optional[str] = None,
    ):
        self.child_directory = child_directory
        self.embedding_name = embedding_name
        self.specialization_directory = specialization_directory
        self.full_retriever = FilterRetriever(self.child_directory, self.embedding_name)
        self.specialization_retriever = FilterRetriever(
            self.specialization_directory, self.embedding_name
        )

    def _create(self):
        pass

    def _exclude_ids(self, filter_keyword, exclude, exclude_ids):
        filter_conditions = {}

        # Handle exclusion of IDs
        if exclude_ids:
            filter_conditions["id"] = {"$nin": exclude_ids}

        # Handle program type filtering
        if filter_keyword:
            if exclude:
                # If exclude is True, exclude these program types
                filter_conditions["program_type"] = {"$nin": filter_keyword}
            else:
                # If exclude is False, include only these program types
                filter_conditions["program_type"] = {"$in": filter_keyword}

        # If we have multiple conditions, wrap them in $and
        if len(filter_conditions) > 1:
            return {"$and": [{key: value} for key, value in filter_conditions.items()]}

        return filter_conditions

    def invoke(
        self,
        rewritten_query: str,
        k: int,
        filter_keyword: str,
        exclude: bool,
        parent_json_directory: str,
        exclude_ids: list,
    ):
        try:
            filter_conditions = self._exclude_ids(filter_keyword, exclude, exclude_ids)
            children_result = self.full_retriever.invoke(
                rewritten_query, filter_conditions, k
            )

            # Extract content from the result
            children_docs = (
                children_result.get("content", []) if children_result else []
            )

            with open(parent_json_directory, "r") as f:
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

    def multiple_invoke(
        self,
        rewritten_query: str,
        parent_json_directory: str,
        k: int,
        filter_keyword: str,
        exclude: bool,
        exclude_ids: list,
    ):
        try:
            filter_conditions = self._exclude_ids(filter_keyword, exclude, exclude_ids)
            children_result = self.full_retriever.invoke(
                rewritten_query, filter_conditions, k
            )
            specialization_result = self.specialization_retriever.invoke(
                rewritten_query, filter_conditions, k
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

            with open(parent_json_directory, "r") as f:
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
