from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
import os

# from dotenv import load_dotenv

# # Load environment variables from .env file
# load_dotenv()

from app.api.controllers import (
    user_router,
    conversation_router,
    message_router,
    health_router,
)
from app.db.database.connection import db_manager
import logging

logger = logging.getLogger(__name__)



# Decorator for pre-loading steps with logging
from functools import wraps
def preload_step(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        logger.info(f"Pre-loading {func.__name__}...")
        import time
        start = time.time()
        try:
            result = func(*args, **kwargs)
            elapsed = time.time() - start
            logger.info(f"✅ {func.__name__.capitalize()} pre-loaded successfully in {elapsed:.2f}s")
            return result
        except Exception as e:
            logger.error(f"⚠️ Failed to pre-load {func.__name__}: {e}")
            return None
    return wrapper


@preload_step
def preload_embedding_model():
    from langchain_huggingface import HuggingFaceEmbeddings
    from app.config import vectorstore_config as config
    embedding_name = config.embeddings_name
    model_kwargs = {"device": "cpu"}
    embeddings = HuggingFaceEmbeddings(
        model_name=embedding_name, model_kwargs=model_kwargs
    )
    _ = embeddings.embed_query("warmup")
    logger.info(f"   Model: {embedding_name}")
    logger.info(f"   Device: CPU (shared across {os.getenv('WORKERS', 'N')} workers)")


@preload_step
def preload_retrievers():
    from app.core.agents.agents import get_cached_child_parent_retriever
    retriever = get_cached_child_parent_retriever()
    logger.info("   All vectorstores are now cached and ready")


@preload_step
def preload_prompts():
    from app.core.src.prompts import preload_all_prompts
    loaded_count, failed_prompts = preload_all_prompts()
    if failed_prompts:
        logger.warning(f" Some prompts failed to load: {', '.join(failed_prompts)}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan - startup and shutdown."""
    logger.info("Starting application...")

    # Startup: Connect to database
    logger.info("Connecting to database...")
    await db_manager.connect()

    # Pre-load prompts from LangSmith (fast, just API calls)
    preload_prompts()

    # Pre-load embedding model to avoid first-request delay
    preload_embedding_model()

    # Pre-load all retrievers (uses the cached embedding model)
    preload_retrievers()

    logger.info(" Application startup complete!")

    yield

    # Shutdown: Disconnect from database
    logger.info("Shutting down application...")
    await db_manager.disconnect()

    # Close HTTP connection pools
    try:
        from app.core.agents.llms import cleanup_http_clients

        await cleanup_http_clients()
    except Exception as e:
        logger.error(f"Failed to cleanup HTTP clients: {e}")

    logger.info("Shutdown complete")


app = FastAPI(
    title="Chatbot API",
    description="API for managing chatbots and conversations with LangSmith feedback system",
    version="1.0.0",
    lifespan=lifespan,
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")


# Root endpoint for API health check
@app.get("/")
async def root():
    return {
        "status": "API is running",
        "message": "Counselling Bot API",
        "version": "1.0.0",
    }


# Add a simple API health check
@app.get("/api")
async def api_health():
    return {"status": "API is running", "message": "Counselling Bot API"}


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:8000",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:8000",
        "*",  # Allow all origins for debugging
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(user_router, prefix="/api", tags=["Authentication", "Users"])
app.include_router(conversation_router, prefix="/api", tags=["Conversations"])
app.include_router(message_router, prefix="/api", tags=["Messages"])
app.include_router(health_router, prefix="/api", tags=["Health"])