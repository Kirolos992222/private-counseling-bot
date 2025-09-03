import json
from collections import defaultdict
from langchain_core.documents import Document
from app.core.src.models import RetrieverConfig
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
import os


class ChildParentSplitter:
    """
    A class to split markdown content into parent and child documents based on headings.
    """

    def __init__(self, chroma_documents_path: str, heading: str):
        """
        Initialize the splitter with the path to the Chroma documents and the heading to split at.
        """
        self.heading = heading
        self.chroma_documents_path = chroma_documents_path
        self.chroma_documents = self._load_chroma_documents()
        self.full_content, self.children_content = self._split_markdown_at_heading()
        self.children_documents = list()
        self.config = RetrieverConfig()

    def _load_chroma_documents(self):
        """
        Load Chroma documents from the specified path.
        """
        try:
            with open(self.chroma_documents_path, "r") as f:
                return json.load(f)
            print(f"{self.chroma_documents_path} loaded successfully.")
        except FileNotFoundError:
            print(
                f"{self.chroma_documents_path} not found. Please ensure the file exists."
            )
            return []

    def _split_markdown_at_heading(self) -> str:
        """
        Split the markdown content at the specified heading and return everything before it.
        """

        full_content = defaultdict()
        children_content = defaultdict()
        for document in self.chroma_documents:
            markdown_content = document.get("page_content", "")
            doc_id = document.get("metadata", "")["id"]
            if not markdown_content:
                print(f"error: No page_content found in document {document}")
                break

            split_index = markdown_content.find(self.heading)
            full_content[doc_id] = markdown_content
            children_content[doc_id] = markdown_content[:split_index].strip()
        return full_content, children_content

    def create_child_documents(self):
        for original_document in self.chroma_documents:
            document = original_document.copy()
            id = original_document.get("metadata", "")["id"]
            document["page_content"] = self.children_content.get(id, "")
            self.children_documents.append(
                Document(
                    page_content=document["page_content"],
                    metadata=document.get("metadata", {}),
                )
            )

    def save_parent_documents(self, output_path: str):
        """
        Save the parent documents to the specified output path.
        """
        with open(output_path, "w") as f:
            json.dump(self.full_content, f, indent=4, ensure_ascii=False)

    def create_vectorstore(self, persist_directory):
        model_name = self.config.embeddings_name
        model_kwargs = {"device": "cpu"}
        encode_kwargs = {"normalize_embeddings": False}

        embeddings = HuggingFaceEmbeddings(
            model_name=model_name,
            model_kwargs=model_kwargs,
            encode_kwargs=encode_kwargs,
        )
        print(f"embeddings loaded: {embeddings}")

        if (
            os.path.exists(persist_directory)
            and os.path.isdir(persist_directory)
            and len(os.listdir(persist_directory)) > 0
        ):
            print(f"loading existing vector store from {persist_directory}")
            vector_store = Chroma(
                embedding_function=embeddings,
                persist_directory=persist_directory,
            )
            print(f"vector store loaded: {vector_store}")
        else:
            print(f"creating new vector store at {persist_directory}")
            vector_store = Chroma(
                embedding_function=embeddings,
                persist_directory=persist_directory,
            )
            print(f"vector store created: {vector_store}")
            print(
                f"adding {len(self.children_documents)} child documents to vector store"
            )
            vector_store.add_documents(documents=self.children_documents)
            print(f"child documents added to vector store")

        return vector_store


if __name__ == "__main__":
    # Example usage
    splitter = ChildParentSplitter(
        "data/processed/chroma_documents.json", "## 📅 Detailed Program Information"
    )
    splitter.create_child_documents()
    splitter.save_parent_documents("data/processed/chroma_parent_documents.json")
    vector_store = splitter.create_vectorstore(
        persist_directory="data/vector_store/secondcup_intfloat_e5_large"
    )
    print("Vector store created with child documents.")
