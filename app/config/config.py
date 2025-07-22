"""Configuration settings for the chatbot application."""
import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()
class Config:
    """Application configuration."""
    
    # MongoDB Settings
    MONGODB_URL: str = os.getenv("MONGODB_URL")
    DATABASE_NAME: str = os.getenv("DATABASE_NAME")
    
    # OpenAI Settings
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    
    # LangSmith Settings
    LANGCHAIN_API_KEY: str = os.getenv("LANGCHAIN_API_KEY")
    LANGCHAIN_PROJECT: str = os.getenv("LANGCHAIN_PROJECT", "counselling-bot")
    LANGCHAIN_TRACING_V2: str = os.getenv("LANGCHAIN_TRACING_V2", "true")
    
    # Streamlit Settings
    PAGE_TITLE: str = "AI Chatbot"
    PAGE_ICON: str = "🤖"
    LAYOUT: str = "wide"
    
    # Application Settings
    MAX_MESSAGES_DISPLAY: int = int(os.getenv("MAX_MESSAGES_DISPLAY", "50"))
    DEFAULT_CONVERSATION_TITLE: str = os.getenv("DEFAULT_CONVERSATION_TITLE", "New Conversation")
    
    @classmethod
    def validate(cls):
        """Validate that all required config values are set."""
        if not cls.MONGODB_URL:
            raise ValueError("MONGODB_URL environment variable is required")
        if not cls.DATABASE_NAME:
            raise ValueError("DATABASE_NAME environment variable is required")
        if not cls.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY environment variable is required")