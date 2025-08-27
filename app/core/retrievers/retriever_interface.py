from abc import ABC, abstractmethod
from typing import Optional
 
class RetrieverInterface(ABC):
    @abstractmethod
    def _create(
        self,
        directory: Optional[str],
        embedding_name: Optional[str],
        filter_criteria: Optional[dict],
        documents_list: Optional[list],
        retriever_list: Optional[list],
    ):
        pass
    
    @abstractmethod
    def invoke(self, rewritten_query: str, parent_json_directory: Optional[str]):
        pass

    @abstractmethod
    def multiple_invoke(self, rewritten_query: str, parent_json_directory: Optional[str]):
        pass

class Excluding(ABC):
        @abstractmethod
        def _exclude_ids(self, filter_keyword: list, exclude: bool, exclude_ids: list):
             pass




