import asyncio
import os
import pickle
import logging
from typing import List, Tuple, Dict
from bs4 import BeautifulSoup
from langchain.schema import Document
from langchain_community.vectorstores import Chroma
from langchain.embeddings.base import Embeddings
from sentence_transformers import SentenceTransformer
import PyPDF2
from langchain_huggingface import HuggingFaceEmbeddings
import re

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)


class CustomEmbeddings(Embeddings):
    def __init__(self, model_name: str):
        try:
            self.model = SentenceTransformer(model_name, trust_remote_code=True)
            logging.info(f"Model {model_name} loaded successfully.")
        except Exception as e:
            logging.error(f"Error loading model {model_name}: {e}")
            raise

    def embed_documents(self, documents: List[str]) -> List[List[float]]:
        return [self.model.encode(d).tolist() for d in documents]

    def embed_query(self, query: str) -> List[float]:
        return self.model.encode([query])[0].tolist()


class WebScrapper:
    def __init__(
        self,
        pages: Dict[str, str],
        file_path: str,
        persist_directory: str,
        model_name: str,
        save_text: bool,
        custom_embeddings: bool = False,
    ):
        self.pages = pages
        self.file_path = file_path
        self.persist_directory = persist_directory
        self.model_name = model_name
        self.save_text = save_text
        self.custom_embeddings = custom_embeddings

    async def fetch_data(self, html: str, url: str) -> Tuple[str, str]:
        """
        Extract text from HTML content.

        Args:
            html (str): HTML content.
            url (str): URL of the document.

        Returns:
            tuple: (processed_text, url).
        """
        soup = BeautifulSoup(html, "html.parser")
        for element in soup(["nav", "footer", "tab", "a"]):
            element.decompose()
        processed_text = soup.get_text(separator=" ")
        processed_text = re.sub(r"(\n\s*){4,}", "\n \n \n ", processed_text)
        clean_text = re.sub(r"(\n\s*){2,3}", "\n \n ", processed_text)
        logging.info(f"Processed data from {url}")
        return clean_text, url

    async def process_pages(self) -> List[Document]:
        """
        Process pages concurrently to extract text and create Document objects.

        Returns:
            List[Document]: List of Document objects.
        """
        tasks = [self.fetch_data(html, url) for url, html in self.pages.items()]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        documents = []
        for result in results:
            processed_text, url = result
            if processed_text:
                documents.append(
                    Document(metadata={"source": url}, page_content=processed_text)
                )
        logging.info(f"Processed {len(documents)} documents.")
        return documents

    async def create_vector_database(self) -> Chroma:
        """
        Asynchronously scrape content and create a vector database.

        Returns:
            Chroma: Vector database instance.
        """
        if os.path.exists(self.persist_directory):
            logging.info(f"Loading vector database from {self.persist_directory}")
            return Chroma(persist_directory=self.persist_directory)

        os.makedirs(self.persist_directory, exist_ok=True)
        documents = await self.process_pages()

        with open(f"{self.file_path}_docs.pkl", "wb") as f:
            pickle.dump(documents, f)
        logging.info(f"Documents saved to {self.file_path}_docs.pkl")

        if self.save_text:
            with open(f"{self.file_path}_docs.txt", "w", encoding="utf-8") as f:
                f.write(str(documents))

        if self.custom_embeddings:
            embeddings = CustomEmbeddings(model_name=self.model_name)
        else:
            embeddings = HuggingFaceEmbeddings(model_name=self.model_name)
        vector_db = Chroma.from_documents(
            documents, embeddings, persist_directory=self.persist_directory
        )
        logging.info(
            f"Vector database created and persisted to {self.persist_directory}"
        )
        return vector_db

    async def add_pdf_to_docs(
        self, pdf_file: str, url_doc: str, doc_obj: List[Document]
    ) -> None:
        """
        Append text from a PDF to the content of a Document object.

        Args:
            pdf_file (str): Path to the PDF file.
            url_doc (str): URL of the target Document.
            doc_obj (List[Document]): List of Document objects.
        """
        try:
            reader = PyPDF2.PdfReader(pdf_file)
            pdf_text = "".join(page.extract_text() for page in reader.pages)

            for doc in doc_obj:
                if doc.metadata["source"] == url_doc:
                    doc.page_content += pdf_text
                    logging.info(
                        f"Appended PDF content from {pdf_file} to document with URL {url_doc}"
                    )
                    return
            logging.warning(f"No document found for URL {url_doc}")
        except Exception as e:
            logging.error(f"Error processing PDF {pdf_file}: {e}")

    async def scrape(self):
        return await self.create_vector_database()
