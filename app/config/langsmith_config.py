from pydantic_settings import BaseSettings


class LangSmithConfig(BaseSettings):
    tracing: bool
    endpoint: str
    api_key: str
    project: str

    class Config:
        env_file = ".env"
        env_prefix = "LANGCHAIN_"
        extra = "ignore"
