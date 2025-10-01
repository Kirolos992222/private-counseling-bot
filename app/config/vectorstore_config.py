from pydantic_settings import BaseSettings


class VectorStoreConfig(BaseSettings):
    embeddings_name: str
    persist_directory: str
    full_vectorstore: str
    specialization_vectorstore: str
    k: int
    apply_filter: bool
    filter_keyword: str | None = None
    json_dir: str

    class Config:
        env_file = ".env"
        extra = "ignore"
